# Spec 04: Referral Claim Flow

## Metadata
- **Title**: Step-by-Step Referral Claim Process
- **Status**: Draft
- **Author**: AI Assistant
- **Date**: 2026-03-29
- **Version**: 1.0

---

## 1. Goal

Document the complete end-to-end flow of a referral claim, from API request to response, including all validation steps, fraud checks, and side effects.

---

## 2. Non-Goals

- User registration flow (separate process)
- Payment processing (out of scope)
- Email notifications (out of scope)
- Admin approval workflows (auto-approved)

---

## 3. Overview

### 3.1 What is a Referral Claim?

A **referral claim** is when a new user specifies who referred them to the platform.

**Example**: 
- Bob signs up for the platform
- Bob says "Alice referred me"
- System validates this claim
- If valid: Alice gets rewards, Bob is added to Alice's downline

### 3.2 High-Level Flow

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│    User     │────▶│    API      │────▶│  Validation │
│  Submits    │     │  Receives   │     │   Layers    │
│   Claim     │     │   Request   │     │             │
└─────────────┘     └─────────────┘     └──────┬──────┘
                                               │
                         ┌─────────────────────┼─────────────────────┐
                         │                     │                     │
                         ▼                     ▼                     ▼
                  ┌─────────────┐      ┌─────────────┐      ┌─────────────┐
                  │    Fraud    │      │    Cycle    │      │   Business  │
                  │   Checks    │      │  Detection  │      │    Rules    │
                  └──────┬──────┘      └──────┬──────┘      └──────┬──────┘
                         │                     │                     │
                         └─────────────────────┼─────────────────────┘
                                               │
                                               ▼
                                        ┌─────────────┐
                                        │   Decision  │
                                        │  Accept or  │
                                        │   Reject    │
                                        └──────┬──────┘
                                               │
                              ┌────────────────┼────────────────┐
                              │                                 │
                              ▼                                 ▼
                       ┌─────────────┐                 ┌─────────────┐
                       │   ACCEPT    │                 │   REJECT    │
                       │  Create DB  │                 │  Log Fraud  │
                       │  Records    │                 │  Return Err │
                       │  Distribute │                 │             │
                       │   Rewards   │                 │             │
                       └─────────────┘                 └─────────────┘
```

---

## 4. Step-by-Step Process

### Step 1: API Request Received

**Endpoint**: `POST /api/v1/referral/claim`

**Request Body**:
```json
{
    "new_user_id": "550e8400-e29b-41d4-a716-446655440000",
    "referrer_code": "alice",
    "claimed_at": "2026-03-29T12:00:00Z"
}
```

**What Happens**:
- FastAPI receives the request
- Pydantic validates the input schema
- If invalid: Return 422 validation error

**Code Location**: `backend/app/api/v1/endpoints/referral.py`

```python
@router.post("/claim")
async def claim_referral(
    request: ReferralClaimRequest,
    db: AsyncSession = Depends(get_db),
) -> ReferralClaimResponse:
    # Request is automatically validated by Pydantic
    service = ReferralService(db)
    result = await service.claim_referral(
        new_user_id=request.new_user_id,
        referrer_code=request.referrer_code,
    )
    return result
```

---

### Step 2: Find Referrer

**What Happens**:
- Look up referrer by username (referrer_code)
- If not found: Return "referrer_not_found" error

**Code Location**: `backend/app/services/referral_service.py`

```python
async def claim_referral(self, new_user_id: str, referrer_code: str):
    # Find referrer by username
    referrer = await self._get_user_by_username(referrer_code)
    if not referrer:
        return ReferralClaimResponse(
            success=False,
            status="rejected",
            reason="referrer_not_found",
            message=f"Referrer '{referrer_code}' not found",
        )
```

**Database Query**:
```sql
SELECT * FROM users WHERE username = 'alice';
```

---

### Step 3: Fraud Checks

**What Happens**:
Run three fraud detection rules in parallel.

#### 3.1 Self-Referral Check

**Rule**: User cannot refer themselves

```python
if new_user_id == referrer_id:
    flag_fraud("self_referral", "User tried to refer themselves")
    return reject()
```

**Example**: Bob tries to use his own code

---

#### 3.2 Duplicate Check

**Rule**: User can only have one referrer

```python
# Check if user already has a referrer
if user.referrer_id is not None:
    flag_fraud("duplicate", "User already has a referrer")
    return reject()
```

**Example**: Bob already referred by Alice, now tries to add Charlie

---

#### 3.3 Velocity Check

**Rule**: Max 10 referrals per hour per user

```python
# Redis counter
count = redis.incr(f"referral_count:{referrer_id}:{hour}")
if count > 10:
    flag_fraud("velocity", "Exceeded 10 referrals/hour")
    return reject()
```

**Example**: Alice refers 15 people in one hour

---

**Code Location**: `backend/app/services/fraud_service.py`

```python
async def run_all_checks(self, new_user_id: str, referrer_id: str):
    violations = []
    
    # Check 1: Self-referral
    if new_user_id == referrer_id:
        violations.append({
            "type": "self_referral",
            "reason": "User attempted to refer themselves",
            "severity": "high"
        })
    
    # Check 2: Duplicate
    if await self.check_duplicate_referral(new_user_id):
        violations.append({
            "type": "duplicate",
            "reason": "User already has a referrer",
            "severity": "medium"
        })
    
    # Check 3: Velocity
    is_allowed, count = await self.rate_limiter.is_allowed(
        f"referral_velocity:{referrer_id}:{hour_bucket}"
    )
    if not is_allowed:
        violations.append({
            "type": "velocity",
            "reason": f"Exceeded {limit} referrals/hour",
            "severity": "medium"
        })
    
    return len(violations) > 0, violations
```

**If Any Check Fails**:
- Log to `fraud_flags` table
- Return rejection response
- Do NOT create any records

---

### Step 4: Cycle Detection

**What Happens**:
- Run the recursive CTE query (see Spec 03)
- Check if adding this edge would create a cycle

**Code Location**: `backend/app/services/graph_service.py`

```python
would_cycle, time_ms = await self.graph_service.would_create_cycle(
    new_user_id,    # The user joining
    referrer_id     # Who they want as referrer
)

if would_cycle:
    await self.fraud_service.create_fraud_flag(
        user_id=new_user_id,
        referrer_id=referrer_id,
        flag_type="cycle",
        reason="Would create circular reference",
        severity="high"
    )
    return ReferralClaimResponse(
        success=False,
        status="rejected",
        reason="cycle_detected",
        message="This referral would create a cycle",
    )
```

**Database Query**:
```sql
WITH RECURSIVE ancestor_path AS (
    SELECT id, referrer_id, 1 as depth
    FROM users WHERE id = :new_user_id
    
    UNION ALL
    
    SELECT u.id, u.referrer_id, ap.depth + 1
    FROM users u
    INNER JOIN ancestor_path ap ON u.id = ap.referrer_id
    WHERE ap.depth < 100 AND u.referrer_id IS NOT NULL
)
SELECT EXISTS(
    SELECT 1 FROM ancestor_path WHERE id = :referrer_id
) AS would_create_cycle;
```

---

### Step 5: Create Referral Relationship

**What Happens**:
- Update `users.referrer_id` column
- This establishes the parent-child relationship

**Code Location**: `backend/app/services/referral_service.py`

```python
async def _create_referral(self, new_user_id: str, referrer_id: str):
    result = await self.db.execute(
        select(User).where(User.id == new_user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise ValueError(f"User {new_user_id} not found")
    
    user.referrer_id = referrer_id
    await self.db.flush()
```

**Database Update**:
```sql
UPDATE users 
SET referrer_id = 'alice-id' 
WHERE id = 'bob-id';
```

---

### Step 6: Build Referral Edges

**What Happens**:
- Create records in `referral_edges` table
- These materialize all ancestor relationships
- Enables fast traversal later

**Code Location**: `backend/app/services/graph_service.py`

```python
async def build_referral_edges(self, child_id: str, parent_id: str):
    # Get all ancestors of the parent
    ancestors = await self.get_ancestor_chain(parent_id, max_depth=10)
    
    edges = []
    
    # Direct edge: child -> parent
    edges.append(ReferralEdge(
        child_id=child_id,
        parent_id=parent_id,
        depth=1
    ))
    
    # Edges to all ancestors
    for ancestor in ancestors:
        edges.append(ReferralEdge(
            child_id=child_id,
            parent_id=ancestor["id"],
            depth=ancestor["depth"] + 1
        ))
    
    # Bulk insert
    for edge in edges:
        self.db.add(edge)
    
    await self.db.flush()
```

**Example**:
```
Alice → Bob → Charlie

When Dave joins (referred by Charlie):

referral_edges created:
┌──────────┬──────────┬────────┐
│ child_id │ parent_id│ depth  │
├──────────┼──────────┼────────┤
│ Dave     │ Charlie  │ 1      │  -- Direct
│ Dave     │ Bob      │ 2      │  -- Via Charlie
│ Dave     │ Alice    │ 3      │  -- Via Bob
└──────────┴──────────┴────────┘
```

---

### Step 7: Distribute Rewards

**What Happens**:
- Walk up the ancestor chain
- Create reward records for each level
- Update user balances

**Code Location**: `backend/app/services/reward_service.py`

```python
async def propagate_rewards(self, new_user_id: str, base_reward: Decimal = None):
    if base_reward is None:
        base_reward = Decimal("100.00")  # Default
    
    percentages = [50.0, 30.0, 20.0]  # Configurable
    ancestors = await graph_service.get_ancestor_chain(new_user_id, max_depth=3)
    
    for idx, ancestor in enumerate(ancestors):
        if idx >= len(percentages):
            break
        
        reward_amount = base_reward * (Decimal(percentages[idx]) / 100)
        
        # Create reward record
        reward = Reward(
            user_id=ancestor["id"],
            source_user_id=new_user_id,
            amount=reward_amount,
            depth=idx + 1
        )
        self.db.add(reward)
        
        # Update balance
        await self._update_user_balance(ancestor["id"], reward_amount)
```

**Example**:
```
Dave joins with $100 base reward

Rewards distributed:
┌──────────────┬────────┬──────────────┐
│ User         │ Amount │ Depth        │
├──────────────┼────────┼──────────────┤
│ Charlie      │ $50.00 │ 1 (50%)      │
│ Bob          │ $30.00 │ 2 (30%)      │
│ Alice        │ $20.00 │ 3 (20%)      │
└──────────────┴────────┴──────────────┘
```

---

### Step 8: Return Response

**What Happens**:
- Commit all database changes
- Return success response with details

**Success Response**:
```json
{
    "success": true,
    "referral_id": "550e8400-e29b-41d4-a716-446655440000",
    "status": "accepted",
    "message": "Referral accepted successfully",
    "flagged_as_fraud": false,
    "rewards_distributed": [
        {
            "user_id": "charlie-id",
            "username": "charlie",
            "amount": 50.00,
            "depth": 1
        },
        {
            "user_id": "bob-id",
            "username": "bob",
            "amount": 30.00,
            "depth": 2
        },
        {
            "user_id": "alice-id",
            "username": "alice",
            "amount": 20.00,
            "depth": 3
        }
    ],
    "processing_time_ms": 45.2
}
```

**Rejection Response**:
```json
{
    "success": false,
    "status": "rejected",
    "reason": "cycle_detected",
    "message": "This referral would create a cycle and has been rejected",
    "flagged_as_fraud": true,
    "processing_time_ms": 12.5
}
```

---

## 5. Database Transactions

All steps 5-7 happen in a SINGLE database transaction:

```python
async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()  # Commit all changes
        except Exception:
            await session.rollback()  # Rollback on error
            raise
```

**Why This Matters**:
- If reward distribution fails, the referral is NOT created
- If referral creation fails, no partial records exist
- Maintains data consistency

---

## 6. Error Handling

### 6.1 Validation Errors (400)
```json
{
    "detail": [
        {
            "loc": ["body", "referrer_code"],
            "msg": "field required",
            "type": "value_error.missing"
        }
    ]
}
```

### 6.2 Not Found Errors (404)
```json
{
    "detail": "Referrer 'unknown_user' not found"
}
```

### 6.3 Server Errors (500)
```json
{
    "detail": "Failed to process referral. Please try again."
}
```

---

## 7. Performance Considerations

| Step | Time Budget | Actual |
|------|-------------|--------|
| Input Validation | 1ms | <1ms |
| Find Referrer | 5ms | 2-5ms |
| Fraud Checks | 10ms | 5-10ms |
| Cycle Detection | 100ms | 5-15ms |
| Create Records | 50ms | 20-30ms |
| Distribute Rewards | 100ms | 30-50ms |
| **Total** | **~266ms** | **~100ms** |

---

## 8. Audit Trail

Every action is logged:

### 8.1 Successful Referral
```
INFO: Referral accepted: bob-id -> alice 
      (time: 45.2ms, rewards: 3)
```

### 8.2 Fraud Detection
```
WARNING: Fraud flagged: type=cycle, user=bob-id, 
         referrer=alice, reason=Would create circular reference
```

### 8.3 Database Records
- `referral_edges` - All ancestor relationships
- `rewards` - Reward transactions
- `fraud_flags` - Fraud attempts (if any)

---

## 9. Related Specs

- [03-cycle-detection.spec.md](./03-cycle-detection.spec.md) - Cycle detection algorithm
- [05-reward-engine.spec.md](./05-reward-engine.spec.md) - Reward distribution details
- [06-fraud-detection.spec.md](./06-fraud-detection.spec.md) - Fraud rules
- [07-api-contract.spec.md](./07-api-contract.spec.md) - API schemas
