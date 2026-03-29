# Spec 01: System Overview

## Metadata
- **Title**: Cycle-Safe Referral Engine - System Overview
- **Status**: Draft
- **Author**: AI Assistant
- **Date**: 2026-03-29
- **Version**: 1.0

---

## 1. Goal

Build a production-ready referral system that enforces a Directed Acyclic Graph (DAG) structure, preventing circular referrals while enabling multi-level reward distribution and real-time fraud detection.

---

## 2. Non-Goals

- **Authentication/Authorization**: Not included (marked as optional in requirements)
- **Payment Processing**: Reward tracking only, no actual payment integration
- **Email Notifications**: No email service integration
- **Mobile Native Apps**: Web dashboard only
- **Multi-tenancy**: Single tenant architecture
- **Real-time WebSocket Updates**: Polling-based dashboard (bonus feature)

---

## 3. Background and Problem Statement

### 3.1 The Problem
Traditional referral systems fail to detect multi-hop cycles:
- **A refers B, B refers C, C refers A** creates a cycle
- This leads to fraud and payout leakage
- Users exploit cycles for infinite rewards

### 3.2 The Solution
Enforce a **Directed Acyclic Graph (DAG)** structure:
- Every user can have **one referrer** (parent)
- **No cycles allowed** - system detects and rejects them
- Rewards flow **upward** through the chain

---

## 4. High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        CLIENT LAYER                              │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │              React Dashboard (Port 5173)                 │  │
│  │  • Metrics Panel  • Graph Visualization  • Fraud Monitor │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │ HTTP/REST
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                        API LAYER                                 │
│                    FastAPI (Port 8000)                           │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │  Referral    │  │    User      │  │  Dashboard   │          │
│  │  Endpoints   │  │  Endpoints   │  │  Endpoints   │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
│  ┌──────────────┐  ┌──────────────┐                              │
│  │    Fraud     │  │   Reward     │                              │
│  │  Endpoints   │  │  Endpoints   │                              │
│  └──────────────┘  └──────────────┘                              │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      SERVICE LAYER                               │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │              GraphService (Cycle Detection)              │  │
│  │  • Recursive CTE path checking                          │  │
│  │  • <100ms response time guarantee                       │  │
│  └──────────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │              FraudService (Detection)                    │  │
│  │  • Self-referral, Velocity, Duplicate checks            │  │
│  └──────────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │              RewardService (Distribution)                │  │
│  │  • Multi-level reward propagation                       │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      DATA LAYER                                  │
│  ┌──────────────────┐      ┌──────────────────┐                │
│  │   PostgreSQL     │      │      Redis       │                │
│  │   Port: 5432     │      │    Port: 6379    │                │
│  └──────────────────┘      └──────────────────┘                │
└─────────────────────────────────────────────────────────────────┘
```

---

## 5. Key Components

### 5.1 Backend (FastAPI)
- **Language**: Python 3.11+
- **Framework**: FastAPI with async support
- **ORM**: SQLAlchemy 2.0 with asyncpg
- **Architecture**: Service-layer pattern

### 5.2 Frontend (React)
- **Framework**: React 18+ with TypeScript
- **Build Tool**: Vite
- **Styling**: Tailwind CSS
- **Graph Viz**: React Flow

### 5.3 Database (PostgreSQL)
- Stores users, referral edges, rewards, fraud flags
- Uses recursive CTEs for graph traversal
- ACID compliance for financial transactions

### 5.4 Cache (Redis)
- Rate limiting counters
- Session storage (if needed)
- Distributed locking (future)

---

## 6. Core Workflows

### 6.1 Referral Claim Flow
```
1. User submits referral claim (new_user → referrer)
2. System validates inputs
3. Run fraud checks (self-ref, velocity, duplicate)
4. Check for cycles using recursive CTE
5. If valid: create relationship, distribute rewards
6. If invalid: reject and flag fraud
```

### 6.2 Reward Distribution Flow
```
1. New user joins with base reward (e.g., $100)
2. System walks up ancestor chain
3. Level 1: 50% = $50 to direct referrer
4. Level 2: 30% = $30 to grand-referrer
5. Level 3: 20% = $20 to great-grand-referrer
```

---

## 7. Performance Budget

| Metric | Target | Measurement |
|--------|--------|-------------|
| Cycle Detection | <100ms | p95 response time |
| Referral Claim | <200ms | End-to-end |
| Dashboard Load | <1s | Initial page load |
| Graph Traversal | <500ms | For 1000 nodes |
| API Availability | 99.9% | Uptime |

---

## 8. Security Considerations

- **Input Validation**: Pydantic schemas enforce types
- **SQL Injection Prevention**: SQLAlchemy ORM (parameterized queries)
- **Rate Limiting**: Redis-based velocity checks
- **Fraud Logging**: All suspicious activity logged
- **CORS**: Whitelist-based origin validation

---

## 9. Test Strategy

| Test Type | Coverage Target | Tools |
|-----------|-----------------|-------|
| Unit Tests | 70% | pytest |
| Integration Tests | 25% | pytest-asyncio + httpx |
| E2E Tests | 5% | Manual testing |

---

## 10. Rollout Plan

### Phase 1: Core Backend
- Database setup
- Cycle detection algorithm
- Basic referral API

### Phase 2: Business Logic
- Fraud detection
- Reward engine
- Graph queries

### Phase 3: Frontend
- Dashboard UI
- API integration
- Graph visualization

### Phase 4: Testing & Documentation
- Unit tests
- Integration tests
- Documentation

---

## 11. Success Criteria

- [ ] Cycle detection works in <100ms
- [ ] DAG structure enforced (zero cycles in production)
- [ ] All fraud rules functional
- [ ] Dashboard displays real-time metrics
- [ ] API documentation complete
- [ ] 80%+ test coverage

---

## 12. Related Specs

- [02-data-model.spec.md](./02-data-model.spec.md) - Database schema
- [03-cycle-detection.spec.md](./03-cycle-detection.spec.md) - Algorithm details
- [04-referral-flow.spec.md](./04-referral-flow.spec.md) - Step-by-step referral process
- [05-reward-engine.spec.md](./05-reward-engine.spec.md) - Reward distribution
- [06-fraud-detection.spec.md](./06-fraud-detection.spec.md) - Fraud rules
- [07-api-contract.spec.md](./07-api-contract.spec.md) - API documentation
- [08-dashboard.spec.md](./08-dashboard.spec.md) - Frontend specs
- [09-deployment.spec.md](./09-deployment.spec.md) - Setup guide
