# Spec 06: Fraud Detection

## Metadata
- **Title**: Fraud Detection and Prevention System
- **Status**: Draft
- **Author**: AI Assistant
- **Date**: 2026-03-29
- **Version**: 1.0

---

## 1. Goal

Implement multiple layers of fraud detection to prevent abuse of the referral system, including self-referrals, velocity attacks, duplicate claims, and circular references.

---

## 2. Non-Goals

- ML-based anomaly detection (future enhancement)
- IP-based geolocation blocking
- Identity verification (KYC)
- Manual review workflows
- Automated account suspension

---

## 3. Fraud Detection Rules

### 3.1 Rule Summary

| Rule | Description | Severity | Implementation |
|------|-------------|----------|----------------|
| **Self-Referral** | User tries to refer themselves | High | Identity comparison |
| **Cycle Detection** | Would create circular reference | High | Recursive CTE |
| **Velocity Limit** | Too many referrals per hour | Medium | Redis counter |
| **Duplicate** | User already has a referrer | Medium | DB constraint check |

### 3.2 Rule Priority

Rules are checked in this order:
1. Self-Referral (cheapest check first)
2. Duplicate Referral
3. Velocity Limit
4. Cycle Detection (most expensive, check last)

---

## 4. Self-Referral Detection

### 4.1 The Rule

**No user can refer themselves.**

### 4.2 Implementation

File: `backend/app/services/fraud_service.py`

```python
async def check_self_referral(
    self,
    new_user_id: str,
    referrer_id: str,
) -> Tuple[bool, Optional[str]]:
    """
    Check if user is trying to refer themselves.
    Returns: (is_fraud, reason)
    """
    if new_user_id == referrer_id:
        return True, "User attempted to refer themselves"
    return False, None
```

### 4.3 Example

```
User: Bob (id: 123)
Action: Bob tries to claim referral with code "bob"
Check: 123 == 123? YES
Result: FRAUD DETECTED
```

### 4.4 Response

```json
{
    "success": false,
    "status": "rejected",
    "reason": "self_referral",
    "message": "User attempted to refer themselves",
    "flagged_as_fraud": true,
    "severity": "high"
}
```

---

## 5. Duplicate Referral Detection

### 5.1 The Rule

**Each user can only have ONE referrer.**

### 5.2 Implementation

```python
async def check_duplicate_referral(
    self,
    new_user_id: str,
) -> Tuple[bool, Optional[str]]:
    """Check if user already has a referrer."""
    result = await self.db.execute(
        select(User.referrer_id).where(User.id == new_user_id)
    )
    existing_referrer = result.scalar_one_or_none()
    
    if existing_referrer:
        return True, f"User already referred by {existing_referrer}"
    return False, None
```

### 5.3 Example

```
Initial State:
- Bob was referred by Alice
- Bob's referrer_id = Alice's ID

Action: Bob tries to add Charlie as referrer
Check: Does Bob have referrer_id? YES (Alice)
Result: FRAUD DETECTED
```

### 5.4 Response

```json
{
    "success": false,
    "status": "rejected",
    "reason": "duplicate",
    "message": "User already has a referrer",
    "flagged_as_fraud": true,
    "severity": "medium"
}
```

---

## 6. Velocity Limit Detection

### 6.1 The Rule

**Maximum 10 referrals per hour per user.**

### 6.2 Why This Matters

Prevents:
- Bot attacks
- Fake account creation
- Reward farming
- System abuse

### 6.3 Implementation

File: `backend/app/db/redis.py`

```python
class RateLimiter:
    def __init__(self, limit: int, window_seconds: int):
        self.limit = limit
        self.window_seconds = window_seconds
    
    async def is_allowed(self, key: str) -> Tuple[bool, int]:
        """
        Check if action is allowed.
        Returns: (is_allowed, current_count)
        """
        redis_client = await get_redis()
        current = await redis_client.incr(key)
        
        if current == 1:
            # First request, set expiry
            await redis_client.expire(key, self.window_seconds)
        
        return current <= self.limit, current
```

File: `backend/app/services/fraud_service.py`

```python
async def check_velocity_limit(
    self,
    referrer_id: str,
) -> Tuple[bool, Optional[str], int]:
    """Check if referrer has exceeded velocity limit."""
    hour_bucket = datetime.utcnow().strftime("%Y%m%d%H")
    key = f"referral_velocity:{referrer_id}:{hour_bucket}"
    
    is_allowed, count = await self.rate_limiter.is_allowed(key)
    
    if not is_allowed:
        return (
            True,
            f"Exceeded {self.rate_limiter.limit} referrals/hour",
            count
        )
    return False, None, count
```

### 6.4 How It Works

```
User: Alice
Time: 2026-03-29 14:00

Redis Key: referral_velocity:alice-id:2026032914

Hour 1 (14:00-14:59):
- Referral 1:  COUNT = 1,  ALLOWED
- Referral 2:  COUNT = 2,  ALLOWED
- ...
- Referral 10: COUNT = 10, ALLOWED
- Referral 11: COUNT = 11, REJECTED (limit exceeded)

Hour 2 (15:00):
- Key expires, new hour bucket: 2026032915
- COUNT resets to 0
```

### 6.5 Response

```json
{
    "success": false,
    "status": "rejected",
    "reason": "velocity",
    "message": "Exceeded 10 referrals/hour",
    "flagged_as_fraud": true,
    "severity": "medium",
    "count": 11
}
```

### 6.6 Configuration

```bash
# Environment variable
REFERRAL_VELOCITY_LIMIT=10
```

---

## 7. Cycle Detection

See [Spec 03: Cycle Detection](./03-cycle-detection.spec.md) for complete details.

### 7.1 Quick Summary

**Rule**: Adding a referral edge must not create a cycle in the graph.

**Implementation**: PostgreSQL Recursive CTE

**Response**:
```json
{
    "success": false,
    "status": "rejected",
    "reason": "cycle_detected",
    "message": "This referral would create a cycle",
    "flagged_as_fraud": true,
    "severity": "high"
}
```

---

## 8. Fraud Flagging System

### 8.1 FraudFlag Model

File: `backend/app/models/fraud_flag.py`

```python
class FraudFlag(Base):
    __tablename__ = "fraud_flags"
    
    id: Mapped[str] = mapped_column(UUID, primary_key=True)
    user_id: Mapped[Optional[str]] = mapped_column(ForeignKey("users.id"))
    referrer_id: Mapped[Optional[str]] = mapped_column(ForeignKey("users.id"))
    flag_type: Mapped[str]  # cycle, self_referral, velocity, duplicate
    reason: Mapped[Optional[str]]
    severity: Mapped[str]  # low, medium, high
    created_at: Mapped[datetime]
    resolved_at: Mapped[Optional[datetime]]
    resolved_by: Mapped[Optional[str]]
```

### 8.2 Creating a Flag

```python
async def create_fraud_flag(
    self,
    user_id: Optional[str],
    referrer_id: Optional[str],
    flag_type: str,
    reason: str,
    severity: str = "medium",
) -> FraudFlag:
    fraud_flag = FraudFlag(
        user_id=user_id,
        referrer_id=referrer_id,
        flag_type=flag_type,
        reason=reason,
        severity=severity,
    )
    self.db.add(fraud_flag)
    await self.db.flush()
    
    logger.warning(
        f"Fraud flagged: type={flag_type}, user={user_id}, "
        f"reason={reason}"
    )
    return fraud_flag
```

### 8.3 Flag Types

| Type | Description | Example |
|------|-------------|---------|
| `cycle` | Would create circular reference | A→B→C→A |
| `self_referral` | User referred themselves | Bob→Bob |
| `velocity` | Too many referrals | 15/hour |
| `duplicate` | User has multiple referrers | Bob→Alice and Bob→Charlie |

### 8.4 Severity Levels

| Level | Action | Examples |
|-------|--------|----------|
| **High** | Immediate rejection, audit log | Cycle, Self-referral |
| **Medium** | Rejection, flag for review | Velocity, Duplicate |
| **Low** | Warning, allow but log | Suspicious pattern |

---

## 9. Complete Fraud Check Flow

```python
async def run_all_checks(
    self,
    new_user_id: str,
    referrer_id: str,
) -> Tuple[bool, List[dict]]:
    """
    Run all fraud detection checks.
    Returns: (is_fraud, list_of_violations)
    """
    violations = []
    
    # Check 1: Self-referral (fastest)
    is_fraud, reason = await self.check_self_referral(
        new_user_id, referrer_id
    )
    if is_fraud:
        violations.append({
            "type": "self_referral",
            "reason": reason,
            "severity": "high"
        })
    
    # Check 2: Duplicate
    is_fraud, reason = await self.check_duplicate_referral(new_user_id)
    if is_fraud:
        violations.append({
            "type": "duplicate",
            "reason": reason,
            "severity": "medium"
        })
    
    # Check 3: Velocity limit
    is_fraud, reason, count = await self.check_velocity_limit(referrer_id)
    if is_fraud:
        violations.append({
            "type": "velocity",
            "reason": reason,
            "severity": "medium",
            "count": count
        })
    
    return len(violations) > 0, violations
```

---

## 10. Fraud Monitoring

### 10.1 Dashboard Panel

The dashboard shows:
- Recent fraud flags
- Statistics by type
- Severity breakdown
- Time trends

### 10.2 API Endpoints

```
GET /api/v1/fraud/flags       # List flags
GET /api/v1/fraud/stats       # Statistics
```

### 10.3 Querying Flags

```python
async def get_fraud_flags(
    self,
    flag_type: Optional[str] = None,
    severity: Optional[str] = None,
    limit: int = 100,
):
    query = select(FraudFlag)
    
    if flag_type:
        query = query.where(FraudFlag.flag_type == flag_type)
    if severity:
        query = query.where(FraudFlag.severity == severity)
    
    query = query.order_by(FraudFlag.created_at.desc())
    query = query.offset(offset).limit(limit)
    
    result = await self.db.execute(query)
    return result.scalars().all()
```

### 10.4 Statistics

```python
async def get_fraud_stats(self):
    # By type
    type_query = select(
        FraudFlag.flag_type,
        func.count(FraudFlag.id)
    ).group_by(FraudFlag.flag_type)
    
    # By severity
    severity_query = select(
        FraudFlag.severity,
        func.count(FraudFlag.id)
    ).group_by(FraudFlag.severity)
    
    # Recent (24h)
    day_ago = datetime.utcnow() - timedelta(days=1)
    recent_query = select(func.count(FraudFlag.id)).where(
        FraudFlag.created_at >= day_ago
    )
```

---

## 11. Testing Fraud Detection

### 11.1 Self-Referral Test

```python
async def test_self_referral_detected():
    result = await referral_service.claim_referral(bob_id, "bob")
    
    assert result.success is False
    assert result.reason == "self_referral"
    assert result.flagged_as_fraud is True
```

### 11.2 Velocity Test

```python
async def test_velocity_limit():
    # Create 11 referrals
    for i in range(11):
        user = await create_user(f"user{i}")
        result = await referral_service.claim_referral(user.id, "alice")
    
    # 11th should be rejected
    assert result.success is False
    assert result.reason == "velocity"
```

### 11.3 Duplicate Test

```python
async def test_duplicate_referral():
    # Bob already referred by Alice
    result = await referral_service.claim_referral(bob_id, "charlie")
    
    assert result.success is False
    assert result.reason == "duplicate"
```

---

## 12. Related Specs

- [03-cycle-detection.spec.md](./03-cycle-detection.spec.md) - Cycle detection algorithm
- [04-referral-flow.spec.md](./04-referral-flow.spec.md) - Complete referral process
