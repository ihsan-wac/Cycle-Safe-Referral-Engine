# Spec 02: Data Model

## Metadata
- **Title**: Database Schema and Entity Relationships
- **Status**: Draft
- **Author**: AI Assistant
- **Date**: 2026-03-29
- **Version**: 1.0

---

## 1. Goal

Define the complete database schema for the referral system, including table structures, relationships, indexes, and constraints that enforce DAG integrity.

---

## 2. Non-Goals

- Migration rollback procedures (handled separately)
- Data archival strategies
- Multi-tenant data isolation
- Time-series optimization for analytics

---

## 3. Entity Relationship Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                              USERS TABLE                                │
├─────────────────────────────────────────────────────────────────────────┤
│ id (PK)          │ UUID      │ Primary identifier                       │
│ email            │ VARCHAR   │ Unique user email                        │
│ username         │ VARCHAR   │ Unique username (used as referral code)  │
│ referrer_id (FK) │ UUID      │ Points to parent user (NULL for root)    │
│ reward_balance   │ DECIMAL   │ Accumulated rewards                      │
│ status           │ VARCHAR   │ active, suspended, flagged               │
│ created_at       │ TIMESTAMP │ Record creation time                     │
│ updated_at       │ TIMESTAMP │ Last update time                         │
└─────────────────────────────────────────────────────────────────────────┘
                                    ▲
                                    │ referrer_id
                                    │
                                    │ (Self-referencing FK)
                                    │
┌─────────────────────────────────────────────────────────────────────────┐
│                          REFERRAL_EDGES TABLE                           │
├─────────────────────────────────────────────────────────────────────────┤
│ id (PK)          │ UUID      │ Primary identifier                       │
│ child_id (FK)    │ UUID      │ The referred user                        │
│ parent_id (FK)   │ UUID      │ The referrer                             │
│ depth            │ INTEGER   │ Distance (1=direct, 2=grandparent, etc)  │
│ created_at       │ TIMESTAMP │ When edge was created                    │
└─────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│                            REWARDS TABLE                                │
├─────────────────────────────────────────────────────────────────────────┤
│ id (PK)          │ UUID      │ Primary identifier                       │
│ user_id (FK)     │ UUID      │ Who received the reward                  │
│ source_user_id   │ UUID      │ Whose referral triggered it              │
│ amount           │ DECIMAL   │ Reward amount                            │
│ depth            │ INTEGER   │ How many levels up from source           │
│ transaction_type │ VARCHAR   │ referral_bonus, adjustment, etc          │
│ created_at       │ TIMESTAMP │ When reward was given                    │
└─────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│                          FRAUD_FLAGS TABLE                              │
├─────────────────────────────────────────────────────────────────────────┤
│ id (PK)          │ UUID      │ Primary identifier                       │
│ user_id (FK)     │ UUID      │ User who triggered flag                  │
│ referrer_id (FK) │ UUID      │ Attempted referrer                       │
│ flag_type        │ VARCHAR   │ cycle, self_referral, velocity, dup      │
│ reason           │ TEXT      │ Human-readable explanation               │
│ severity         │ VARCHAR   │ low, medium, high                        │
│ created_at       │ TIMESTAMP │ When flag was created                    │
│ resolved_at      │ TIMESTAMP │ When flag was resolved (NULL if open)    │
│ resolved_by      │ UUID      │ Who resolved the flag                    │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Table Definitions

### 4.1 Users Table

**Purpose**: Stores all users in the system. Each user is a node in the referral graph.

```sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    username VARCHAR(100) UNIQUE NOT NULL,
    referrer_id UUID REFERENCES users(id) ON DELETE SET NULL,
    reward_balance DECIMAL(15,2) DEFAULT 0.00 NOT NULL,
    status VARCHAR(20) DEFAULT 'active' NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_users_referrer_id ON users(referrer_id);
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_status ON users(status);
```

**Key Points**:
- `referrer_id` is self-referencing foreign key
- `ON DELETE SET NULL` allows users to be deleted without breaking the chain
- `username` serves as the referral code

### 4.2 Referral Edges Table

**Purpose**: Explicitly stores all ancestor relationships for fast traversal.

```sql
CREATE TABLE referral_edges (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    child_id UUID REFERENCES users(id) ON DELETE CASCADE NOT NULL,
    parent_id UUID REFERENCES users(id) ON DELETE CASCADE NOT NULL,
    depth INTEGER NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(child_id, parent_id)
);

-- Indexes
CREATE INDEX idx_referral_edges_child ON referral_edges(child_id);
CREATE INDEX idx_referral_edges_parent ON referral_edges(parent_id);
CREATE INDEX idx_referral_edges_depth ON referral_edges(depth);
```

**Why This Table Exists**:
- Without it, finding all ancestors requires walking the chain one by one
- With it, we can get all ancestors in a single query
- Materializes the transitive closure of the graph

**Example Data**:
```
Chain: Alice → Bob → Charlie

referral_edges:
┌──────────┬──────────┬────────┐
│ child_id │ parent_id│ depth  │
├──────────┼──────────┼────────┤
│ Bob      │ Alice    │ 1      │  -- Bob's direct referrer is Alice
│ Charlie  │ Bob      │ 1      │  -- Charlie's direct referrer is Bob
│ Charlie  │ Alice    │ 2      │  -- Charlie's grand-referrer is Alice
└──────────┴──────────┴────────┘
```

### 4.3 Rewards Table

**Purpose**: Tracks all reward transactions.

```sql
CREATE TABLE rewards (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE NOT NULL,
    source_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    amount DECIMAL(15,2) NOT NULL,
    depth INTEGER NOT NULL,
    transaction_type VARCHAR(50) DEFAULT 'referral_bonus' NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_rewards_user_id ON rewards(user_id);
CREATE INDEX idx_rewards_source_user ON rewards(source_user_id);
CREATE INDEX idx_rewards_created ON rewards(created_at);
```

**Key Points**:
- `source_user_id` tracks who triggered the reward
- `depth` indicates the level in the chain (1=direct, 2=grandparent, etc)
- Immutable - no updates allowed (append-only)

### 4.4 Fraud Flags Table

**Purpose**: Records all suspicious activities for audit and review.

```sql
CREATE TABLE fraud_flags (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    referrer_id UUID REFERENCES users(id) ON DELETE SET NULL,
    flag_type VARCHAR(50) NOT NULL,
    reason TEXT,
    severity VARCHAR(20) DEFAULT 'medium' NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    resolved_at TIMESTAMP WITH TIME ZONE,
    resolved_by UUID REFERENCES users(id) ON DELETE SET NULL
);

-- Indexes
CREATE INDEX idx_fraud_flags_user ON fraud_flags(user_id);
CREATE INDEX idx_fraud_flags_type ON fraud_flags(flag_type);
CREATE INDEX idx_fraud_flags_severity ON fraud_flags(severity);
CREATE INDEX idx_fraud_flags_created ON fraud_flags(created_at);
```

**Flag Types**:
- `cycle` - Would create circular reference
- `self_referral` - User tried to refer themselves
- `velocity` - Exceeded referral rate limit
- `duplicate` - User already has a referrer

---

## 5. Relationships Explained

### 5.1 Self-Referencing Users Table

```
Alice (id: 1)
  └── Bob (id: 2, referrer_id: 1)
        └── Charlie (id: 3, referrer_id: 2)

SQL Representation:
users:
┌────┬──────────┬────────────┐
│ id │ username │ referrer_id│
├────┼──────────┼────────────┤
│ 1  │ alice    │ NULL       │
│ 2  │ bob      │ 1          │
│ 3  │ charlie  │ 2          │
└────┴──────────┴────────────┘
```

**How it works**:
- `referrer_id` points to the parent user
- NULL means root user (no referrer)
- Forms a tree structure

### 5.2 Referral Edges as Materialized Path

```
When Bob refers Charlie:

1. Create users record: Charlie with referrer_id = Bob
2. Create edges:
   - Charlie → Bob (depth 1)
   - Charlie → Alice (depth 2, auto-generated)

This allows O(1) lookup of any ancestor relationship.
```

---

## 6. Indexes and Performance

### 6.1 Index Strategy

| Table | Column | Reason |
|-------|--------|--------|
| users | referrer_id | Finding all children of a user |
| users | email | Login lookups |
| users | username | Referral code lookups |
| referral_edges | child_id | Finding all ancestors |
| referral_edges | parent_id | Finding all descendants |
| rewards | user_id | Reward history queries |
| fraud_flags | user_id | User's fraud history |
| fraud_flags | flag_type | Filtering by type |

### 6.2 Query Patterns

**Find all ancestors of a user** (for cycle detection):
```sql
WITH RECURSIVE ancestor_chain AS (
    SELECT id, referrer_id FROM users WHERE id = :user_id
    UNION ALL
    SELECT u.id, u.referrer_id
    FROM users u
    JOIN ancestor_chain ac ON u.id = ac.referrer_id
)
SELECT * FROM ancestor_chain;
```

**Find all descendants of a user**:
```sql
WITH RECURSIVE descendants AS (
    SELECT id FROM users WHERE referrer_id = :user_id
    UNION ALL
    SELECT u.id
    FROM users u
    JOIN descendants d ON u.referrer_id = d.id
)
SELECT * FROM descendants;
```

---

## 7. Constraints and Data Integrity

### 7.1 Database-Level Constraints

```sql
-- Prevent duplicate emails
ALTER TABLE users ADD CONSTRAINT unique_email UNIQUE (email);

-- Prevent duplicate usernames (referral codes)
ALTER TABLE users ADD CONSTRAINT unique_username UNIQUE (username);

-- Prevent duplicate edges
ALTER TABLE referral_edges ADD CONSTRAINT unique_edge UNIQUE (child_id, parent_id);

-- Ensure positive reward amounts
ALTER TABLE rewards ADD CONSTRAINT positive_amount CHECK (amount > 0);

-- Ensure valid status values
ALTER TABLE users ADD CONSTRAINT valid_status 
    CHECK (status IN ('active', 'suspended', 'flagged'));
```

### 7.2 Application-Level Constraints

- **Cycle Prevention**: Checked in GraphService before any insert
- **Self-Referral**: Checked in FraudService
- **Velocity Limits**: Enforced via Redis counters

---

## 8. Data Lifecycle

### 8.1 User Creation
```
1. Insert into users table
2. If has referrer:
   a. Run cycle detection
   b. Create referral_edges records
   c. Create rewards records
```

### 8.2 Referral Claim
```
1. Update users.referrer_id
2. Insert referral_edges (all ancestors)
3. Insert rewards (for all ancestors)
4. Update users.reward_balance (for all ancestors)
```

### 8.3 Fraud Detection
```
1. Insert into fraud_flags
2. Optionally update users.status to 'flagged'
```

---

## 9. Security Considerations

- **No plain text passwords** (auth not implemented)
- **No PII in logs** (emails/usernames logged carefully)
- **Audit trail** via fraud_flags and rewards tables
- **Immutable rewards** (append-only, no updates)

---

## 10. Rollback Plan

If schema migration fails:
1. Restore from backup
2. Application maintains backward compatibility
3. No destructive changes without dual-write period

---

## 11. Next Steps

See related specs:
- [03-cycle-detection.spec.md](./03-cycle-detection.spec.md) - How cycle detection works
- [04-referral-flow.spec.md](./04-referral-flow.spec.md) - Step-by-step referral process
