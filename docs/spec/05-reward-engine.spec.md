# Spec 05: Reward Engine

## Metadata
- **Title**: Multi-Level Reward Distribution System
- **Status**: Draft
- **Author**: AI Assistant
- **Date**: 2026-03-29
- **Version**: 1.0

---

## 1. Goal

Implement a configurable reward distribution system that propagates rewards upward through the referral chain, with configurable depth levels and percentage splits.

---

## 2. Non-Goals

- Actual payment processing (only tracks rewards)
- Withdrawal/transfer mechanisms
- Tax calculation
- Multi-currency support
- Dynamic percentage adjustment (config file only)

---

## 3. Overview

### 3.1 How Rewards Work

When a new user joins:
1. A **base reward** is allocated (e.g., $100)
2. This reward is **split** among ancestors
3. Each ancestor gets a **percentage** based on their depth
4. Rewards are **cumulative** - users earn from all their descendants

### 3.2 Example Walkthrough

```
New User: Dave joins with $100 base reward

Referral Chain:
Alice (Root)
└── Bob (Depth 1 from Alice)
    └── Charlie (Depth 1 from Bob, Depth 2 from Alice)
        └── Dave (New User)

Reward Distribution:
┌─────────────┬────────┬─────────────┬─────────────────────┐
│ Recipient   │ Depth  │ Percentage  │ Amount              │
├─────────────┼────────┼─────────────┼─────────────────────┤
│ Charlie     │ 1      │ 50%         │ $50.00              │
│ Bob         │ 2      │ 30%         │ $30.00              │
│ Alice       │ 3      │ 20%         │ $20.00              │
└─────────────┴────────┴─────────────┴─────────────────────┘

Total Distributed: $100.00
Dave receives: $0 (he's the new user, not a referrer)
```

---

## 4. Configuration

### 4.1 Environment Variables

```bash
# Max levels to distribute rewards
REFERRAL_MAX_DEPTH=3

# Percentage at each level (must sum to 100 or less)
REFERRAL_REWARD_PERCENTAGES=[50.0, 30.0, 20.0]

# Default reward amount for new users
REFERRAL_BASE_REWARD=100.0
```

### 4.2 Configuration Code

File: `backend/app/core/config.py`

```python
class Settings(BaseSettings):
    referral_max_depth: int = 3
    referral_reward_percentages: List[float] = [50.0, 30.0, 20.0]
    referral_base_reward: float = 100.0
```

### 4.3 Validation Rules

- `max_depth` must be between 1 and 10
- `percentages` length must match `max_depth`
- Each percentage must be between 0 and 100
- Sum of percentages should be ≤ 100 (can be less for platform cut)

---

## 5. Algorithm

### 5.1 High-Level Flow

```python
async def propagate_rewards(new_user_id: str, base_reward: Decimal):
    # 1. Get ancestor chain
    ancestors = await get_ancestor_chain(new_user_id, max_depth)
    
    # 2. For each ancestor, calculate and distribute reward
    for idx, ancestor in enumerate(ancestors):
        percentage = percentages[idx]
        reward_amount = base_reward * (percentage / 100)
        
        # 3. Create reward record
        await create_reward(
            user_id=ancestor.id,
            source_user_id=new_user_id,
            amount=reward_amount,
            depth=idx + 1
        )
        
        # 4. Update user's balance
        await update_balance(ancestor.id, reward_amount)
```

### 5.2 Detailed Implementation

File: `backend/app/services/reward_service.py`

```python
class RewardService:
    async def propagate_rewards(
        self,
        new_user_id: str,
        base_reward: Optional[Decimal] = None,
    ) -> List[RewardDistribution]:
        """
        Propagate rewards up the referral chain.
        """
        # Use default if not specified
        if base_reward is None:
            base_reward = Decimal(str(settings.referral_base_reward))
        
        # Get configuration
        percentages = settings.referral_reward_percentages
        max_depth = settings.referral_max_depth
        
        distributions = []
        
        # Get ancestors (upward chain)
        from app.services.graph_service import GraphService
        graph_service = GraphService(self.db)
        
        ancestors = await graph_service.get_ancestor_chain(
            new_user_id,
            max_depth=max_depth
        )
        
        # Get new user info for logging
        result = await self.db.execute(
            select(User).where(User.id == new_user_id)
        )
        new_user = result.scalar_one_or_none()
        new_username = new_user.username if new_user else "Unknown"
        
        # Distribute to each ancestor
        for idx, ancestor in enumerate(ancestors):
            if idx >= len(percentages):
                break
            
            percentage = percentages[idx]
            reward_amount = base_reward * (Decimal(percentage) / Decimal(100))
            
            # Create reward record
            reward = Reward(
                user_id=ancestor["id"],
                source_user_id=new_user_id,
                amount=reward_amount,
                depth=idx + 1,
                transaction_type="referral_bonus"
            )
            self.db.add(reward)
            
            # Update user's balance
            await self._update_user_balance(ancestor["id"], reward_amount)
            
            # Track distribution
            distributions.append(
                RewardDistribution(
                    user_id=ancestor["id"],
                    username=ancestor["username"],
                    amount=reward_amount,
                    depth=idx + 1
                )
            )
            
            logger.info(
                f"Reward distributed: ${reward_amount} to {ancestor['username']} "
                f"(depth {idx + 1}, source: {new_username})"
            )
        
        await self.db.flush()
        return distributions
```

---

## 6. Data Models

### 6.1 Reward Record

File: `backend/app/models/reward.py`

```python
class Reward(Base):
    __tablename__ = "rewards"
    
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    source_user_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True
    )
    amount: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False
    )
    depth: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )
    transaction_type: Mapped[str] = mapped_column(
        String(50),
        default="referral_bonus"
    )
    created_at: Mapped[datetime]
```

**Fields Explained**:
- `user_id`: Who received the reward
- `source_user_id`: Whose referral triggered this (for audit)
- `amount`: Dollar amount
- `depth`: Level in chain (1=direct, 2=grandparent, etc)
- `transaction_type`: For future expansion

### 6.2 User Balance

File: `backend/app/models/user.py`

```python
class User(Base):
    reward_balance: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        default=Decimal("0.00"),
        nullable=False
    )
```

**Important**: Balance is denormalized for fast reads. Source of truth is `rewards` table.

---

## 7. Distribution Scenarios

### 7.1 Standard 3-Level Distribution

```
Configuration:
- Max Depth: 3
- Percentages: [50%, 30%, 20%]
- Base Reward: $100

Chain: Alice → Bob → Charlie → Dave

Dave joins → $100 distributed:
- Charlie (Depth 1): $50.00
- Bob (Depth 2): $30.00
- Alice (Depth 3): $20.00
```

### 7.2 Shorter Chain

```
Chain: Alice → Bob → Charlie

Charlie joins → $100 distributed:
- Bob (Depth 1): $50.00
- Alice (Depth 2): $30.00

Note: No level 3 reward because chain is only 2 deep
```

### 7.3 Longer Chain

```
Chain: Alice → Bob → Charlie → Dave → Eve

Eve joins → $100 distributed:
- Dave (Depth 1): $50.00
- Charlie (Depth 2): $30.00
- Bob (Depth 3): $20.00

Note: Alice gets nothing because max_depth=3
```

### 7.4 Root User Joins

```
Chain: Alice (root, no referrer)

Alice joins → No rewards distributed
(No ancestors to reward)
```

---

## 8. Reward Calculation Examples

### 8.1 Exact Amounts

| Base | Level 1 (50%) | Level 2 (30%) | Level 3 (20%) |
|------|---------------|---------------|---------------|
| $100 | $50.00 | $30.00 | $20.00 |
| $250 | $125.00 | $75.00 | $50.00 |
| $500 | $250.00 | $150.00 | $100.00 |
| $1000 | $500.00 | $300.00 | $200.00 |

### 8.2 Rounding Behavior

```python
# Decimal ensures precise arithmetic
amount = Decimal("100.00") * (Decimal("50") / Decimal("100"))
# Result: Decimal("50.00")  (exact)

# NOT floating point!
amount = 100.00 * 0.50
# Result: 50.0 (potential floating point errors)
```

---

## 9. Queries and Analytics

### 9.1 Total Rewards for User

```sql
SELECT 
    COUNT(*) as total_rewards,
    SUM(amount) as total_amount
FROM rewards
WHERE user_id = :user_id;
```

### 9.2 Rewards by Depth

```sql
SELECT 
    depth,
    COUNT(*) as count,
    SUM(amount) as total
FROM rewards
WHERE user_id = :user_id
GROUP BY depth
ORDER BY depth;
```

### 9.3 Top Earners

```sql
SELECT 
    u.username,
    SUM(r.amount) as total_earned
FROM rewards r
JOIN users u ON r.user_id = u.id
GROUP BY u.id, u.username
ORDER BY total_earned DESC
LIMIT 10;
```

### 9.4 Platform Statistics

```sql
SELECT 
    COUNT(*) as total_transactions,
    SUM(amount) as total_distributed,
    AVG(amount) as avg_reward
FROM rewards;
```

---

## 10. Edge Cases

### 10.1 Zero Base Reward

```python
if base_reward <= 0:
    return []  # No rewards to distribute
```

### 10.2 Zero Percentage

```python
percentages = [50.0, 0.0, 20.0]  # Level 2 gets nothing

# Skip zero percentages
if percentage <= 0:
    continue
```

### 10.3 Missing Ancestors

```python
# If ancestor was deleted, stop distribution
if not ancestor:
    break
```

### 10.4 Very Deep Chains

```python
# Max depth limit prevents excessive computation
ancestors = await get_ancestor_chain(new_user_id, max_depth=10)
# Only first 10 ancestors processed
```

---

## 11. Testing

### 11.1 Unit Tests

```python
async def test_reward_distribution():
    # Setup: Alice → Bob
    # Action: Charlie joins (referred by Bob)
    
    rewards = await reward_service.propagate_rewards(charlie_id)
    
    assert len(rewards) == 2  # Bob and Alice
    assert rewards[0].amount == Decimal("50.00")  # Bob
    assert rewards[1].amount == Decimal("30.00")  # Alice
```

### 11.2 Integration Tests

```python
async def test_end_to_end_referral_with_rewards():
    # Full referral flow
    result = await referral_service.claim_referral(charlie_id, "bob")
    
    assert result.success is True
    assert len(result.rewards_distributed) == 2
    
    # Verify database state
    bob = await get_user(bob_id)
    assert bob.reward_balance == Decimal("50.00")
```

---

## 12. Related Specs

- [02-data-model.spec.md](./02-data-model.spec.md) - Database schema
- [04-referral-flow.spec.md](./04-referral-flow.spec.md) - Complete referral process
- [07-api-contract.spec.md](./07-api-contract.spec.md) - API for reward queries
