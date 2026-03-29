# Spec 07: API Contract

## Metadata
- **Title**: REST API Specification
- **Status**: Draft
- **Author**: AI Assistant
- **Date**: 2026-03-29
- **Version**: 1.0

---

## 1. Goal

Define complete API contracts for all endpoints including request/response schemas, status codes, and error handling.

---

## 2. Base Configuration

### 2.1 Base URL

```
Development: http://localhost:8000/api/v1
Production:  https://api.example.com/api/v1
```

### 2.2 Content Type

All requests and responses use `application/json`.

### 2.3 Authentication

Not implemented (see Non-Goals in overview spec).

### 2.4 Common Headers

```http
Content-Type: application/json
Accept: application/json
```

---

## 3. Endpoints Overview

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/referral/claim` | POST | Claim a referral |
| `/user` | POST | Create user |
| `/user/{id}` | GET | Get user |
| `/user/{id}/graph` | GET | Get referral graph |
| `/user/{id}/rewards` | GET | Get rewards |
| `/fraud/flags` | GET | List fraud flags |
| `/fraud/stats` | GET | Fraud statistics |
| `/dashboard/metrics` | GET | Dashboard metrics |
| `/dashboard/activity` | GET | Activity feed |

---

## 4. Health Check

### 4.1 GET /health

Check if service is running.

**Response 200 OK**:
```json
{
    "status": "healthy",
    "version": "0.1.0"
}
```

---

## 5. Referral Endpoints

### 5.1 POST /referral/claim

Submit a referral claim.

**Request**:
```json
{
    "new_user_id": "550e8400-e29b-41d4-a716-446655440000",
    "referrer_code": "alice",
    "claimed_at": "2026-03-29T12:00:00Z"
}
```

**Schema**:
```typescript
interface ReferralClaimRequest {
    new_user_id: string;      // UUID of new user
    referrer_code: string;    // Username of referrer
    claimed_at?: string;      // ISO 8601 timestamp (optional)
}
```

**Success Response 200 OK**:
```json
{
    "success": true,
    "referral_id": "550e8400-e29b-41d4-a716-446655440000",
    "status": "accepted",
    "message": "Referral accepted successfully",
    "flagged_as_fraud": false,
    "rewards_distributed": [
        {
            "user_id": "123e4567-e89b-12d3-a456-426614174000",
            "username": "alice",
            "amount": 50.00,
            "depth": 1
        }
    ],
    "processing_time_ms": 45.2
}
```

**Rejection Response 200 OK**:
```json
{
    "success": false,
    "referral_id": null,
    "status": "rejected",
    "reason": "cycle_detected",
    "message": "This referral would create a cycle",
    "flagged_as_fraud": true,
    "rewards_distributed": [],
    "processing_time_ms": 12.5
}
```

**Error Response 422 Validation Error**:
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

**Possible Reasons**:
- `referrer_not_found` - Referrer doesn't exist
- `cycle_detected` - Would create circular reference
- `self_referral` - User tried to refer themselves
- `velocity` - Exceeded rate limit
- `duplicate` - User already has referrer

---

## 6. User Endpoints

### 6.1 POST /user

Create a new user.

**Request**:
```json
{
    "email": "bob@example.com",
    "username": "bob",
    "referrer_id": null
}
```

**Schema**:
```typescript
interface UserCreateRequest {
    email: string;        // Valid email address
    username: string;     // 3-100 characters, unique
    referrer_id?: string; // Optional UUID of referrer
}
```

**Response 201 Created**:
```json
{
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "email": "bob@example.com",
    "username": "bob",
    "referrer_id": null,
    "reward_balance": 0.00,
    "status": "active",
    "created_at": "2026-03-29T12:00:00Z",
    "updated_at": "2026-03-29T12:00:00Z"
}
```

**Error Response 409 Conflict**:
```json
{
    "detail": "User with this email or username already exists"
}
```

### 6.2 GET /user/{id}

Get user by ID.

**Response 200 OK**:
```json
{
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "email": "bob@example.com",
    "username": "bob",
    "referrer_id": "123e4567-e89b-12d3-a456-426614174000",
    "reward_balance": 150.00,
    "status": "active",
    "created_at": "2026-03-29T12:00:00Z",
    "updated_at": "2026-03-29T12:00:00Z"
}
```

**Error Response 404 Not Found**:
```json
{
    "detail": "User not found"
}
```

### 6.3 GET /user/{id}/graph

Get user's referral graph (ancestors and descendants).

**Query Parameters**:
- `max_depth` (optional, default: 5, max: 10) - Max depth for descendants

**Response 200 OK**:
```json
{
    "user": {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "username": "bob",
        "email": "bob@example.com",
        "reward_balance": 150.00,
        "status": "active"
    },
    "ancestors": [
        {
            "id": "123e4567-e89b-12d3-a456-426614174000",
            "username": "alice",
            "email": "alice@example.com",
            "reward_balance": 500.00,
            "status": "active",
            "referrer_id": null,
            "depth": 1
        }
    ],
    "descendants": [
        {
            "id": "789e0123-e89b-12d3-a456-426614174999",
            "username": "charlie",
            "email": "charlie@example.com",
            "reward_balance": 50.00,
            "status": "active",
            "depth": 1,
            "children": []
        }
    ],
    "total_descendants": 1,
    "max_depth": 1
}
```

### 6.4 GET /user/{id}/rewards

Get user's reward history.

**Query Parameters**:
- `limit` (optional, default: 100, max: 500)
- `offset` (optional, default: 0)

**Response 200 OK**:
```json
[
    {
        "id": "reward-uuid-1",
        "user_id": "550e8400-e29b-41d4-a716-446655440000",
        "source_user_id": "789e0123-e89b-12d3-a456-426614174999",
        "amount": 50.00,
        "depth": 1,
        "transaction_type": "referral_bonus",
        "created_at": "2026-03-29T12:00:00Z"
    }
]
```

---

## 7. Fraud Endpoints

### 7.1 GET /fraud/flags

List fraud flags with optional filtering.

**Query Parameters**:
- `flag_type` (optional) - Filter by type (cycle, self_referral, velocity, duplicate)
- `severity` (optional) - Filter by severity (low, medium, high)
- `limit` (optional, default: 100, max: 500)
- `offset` (optional, default: 0)

**Response 200 OK**:
```json
{
    "flags": [
        {
            "id": "flag-uuid-1",
            "user_id": "550e8400-e29b-41d4-a716-446655440000",
            "referrer_id": "123e4567-e89b-12d3-a456-426614174000",
            "flag_type": "cycle",
            "reason": "Would create circular reference",
            "severity": "high",
            "created_at": "2026-03-29T12:00:00Z",
            "resolved_at": null,
            "resolved_by": null
        }
    ],
    "total": 1,
    "limit": 100,
    "offset": 0
}
```

### 7.2 GET /fraud/stats

Get fraud detection statistics.

**Response 200 OK**:
```json
{
    "total_flags": 45,
    "by_type": {
        "cycle": 5,
        "self_referral": 10,
        "velocity": 20,
        "duplicate": 10
    },
    "by_severity": {
        "high": 15,
        "medium": 30,
        "low": 0
    },
    "recent_24h": 3
}
```

---

## 8. Dashboard Endpoints

### 8.1 GET /dashboard/metrics

Get system metrics for dashboard.

**Response 200 OK**:
```json
{
    "total_users": 1000,
    "active_users": 950,
    "suspended_users": 50,
    "total_referrals": 850,
    "valid_referrals": 820,
    "rejected_referrals": 30,
    "fraud_attempts": 45,
    "total_rewards_distributed": 12500.00,
    "avg_response_time_ms": 45.0,
    "cycle_detection_checks": 850
}
```

**Field Descriptions**:
- `total_users` - Total registered users
- `active_users` - Users with status='active'
- `suspended_users` - Users with status='suspended'
- `total_referrals` - Users with a referrer
- `valid_referrals` - Successfully accepted referrals
- `rejected_referrals` - Rejected referrals (fraud)
- `fraud_attempts` - Total fraud flags
- `total_rewards_distributed` - Sum of all rewards
- `avg_response_time_ms` - Average API response time
- `cycle_detection_checks` - Number of cycle checks performed

### 8.2 GET /dashboard/activity

Get recent activity feed.

**Query Parameters**:
- `limit` (optional, default: 50, max: 200)

**Response 200 OK**:
```json
{
    "events": [
        {
            "event_id": "evt-uuid-1",
            "event_type": "user_registered",
            "user_id": "550e8400-e29b-41d4-a716-446655440000",
            "username": "bob",
            "description": "New user registered: bob",
            "metadata": {
                "email": "bob@example.com"
            },
            "timestamp": "2026-03-29T12:00:00Z"
        },
        {
            "event_id": "evt-uuid-2",
            "event_type": "reward_distributed",
            "user_id": "123e4567-e89b-12d3-a456-426614174000",
            "username": "alice",
            "description": "Reward distributed: $50.00 to alice",
            "metadata": {
                "amount": 50.00,
                "depth": 1,
                "source_user_id": "550e8400-e29b-41d4-a716-446655440000"
            },
            "timestamp": "2026-03-29T12:00:01Z"
        },
        {
            "event_id": "evt-uuid-3",
            "event_type": "fraud_detected",
            "description": "Fraud detected: cycle",
            "metadata": {
                "flag_type": "cycle",
                "severity": "high"
            },
            "timestamp": "2026-03-29T12:05:00Z"
        }
    ],
    "total_count": 3,
    "has_more": false
}
```

**Event Types**:
- `user_registered` - New user created
- `referral_claimed` - Referral processed
- `reward_distributed` - Reward given
- `fraud_detected` - Fraud flag created

---

## 9. Error Handling

### 9.1 Common Error Codes

| Status | Code | Description |
|--------|------|-------------|
| 400 | Bad Request | Invalid request format |
| 404 | Not Found | Resource doesn't exist |
| 409 | Conflict | Resource already exists |
| 422 | Validation Error | Schema validation failed |
| 500 | Internal Error | Server error |

### 9.2 Error Response Format

```json
{
    "detail": "Human readable error message"
}
```

For validation errors:
```json
{
    "detail": [
        {
            "loc": ["body", "field_name"],
            "msg": "error description",
            "type": "error_type"
        }
    ]
}
```

---

## 10. Rate Limiting

### 10.1 Limits

| Endpoint | Limit | Window |
|----------|-------|--------|
| All endpoints | 100 | 1 minute |
| Referral claim | 10 | 1 hour (per referrer) |

### 10.2 Rate Limit Response

```http
HTTP/1.1 429 Too Many Requests
Retry-After: 3600

{
    "detail": "Rate limit exceeded"
}
```

---

## 11. Testing

### 11.1 Example cURL Commands

```bash
# Health check
curl http://localhost:8000/health

# Create user
curl -X POST http://localhost:8000/api/v1/user \
  -H "Content-Type: application/json" \
  -d '{"email":"bob@example.com","username":"bob"}'

# Claim referral
curl -X POST http://localhost:8000/api/v1/referral/claim \
  -H "Content-Type: application/json" \
  -d '{"new_user_id":"uuid","referrer_code":"alice"}'

# Get metrics
curl http://localhost:8000/api/v1/dashboard/metrics
```

### 11.2 Testing with Swagger UI

Visit `http://localhost:8000/docs` for interactive API testing.

---

## 12. Related Specs

- [01-overview.spec.md](./01-overview.spec.md) - System overview
- [04-referral-flow.spec.md](./04-referral-flow.spec.md) - Referral process
