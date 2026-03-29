# Cycle-Safe Referral Engine - Specification Documents

Welcome to the comprehensive specification for the Cycle-Safe Referral Engine. This documentation is designed to be handed to any developer who needs to understand, maintain, or extend the system.

---

## 📚 Reading Guide

### For New Developers (Start Here)

**Reading Order**:
1. [01-overview.spec.md](./01-overview.spec.md) - Understand the big picture
2. [02-data-model.spec.md](./02-data-model.spec.md) - Learn the database structure
3. [09-deployment.spec.md](./09-deployment.spec.md) - Get the system running

### For Backend Developers

**Reading Order**:
1. [01-overview.spec.md](./01-overview.spec.md) - System overview
2. [02-data-model.spec.md](./02-data-model.spec.md) - Database schema
3. [03-cycle-detection.spec.md](./03-cycle-detection.spec.md) - Core algorithm
4. [04-referral-flow.spec.md](./04-referral-flow.spec.md) - Complete referral process
5. [05-reward-engine.spec.md](./05-reward-engine.spec.md) - Reward distribution
6. [06-fraud-detection.spec.md](./06-fraud-detection.spec.md) - Fraud rules
7. [07-api-contract.spec.md](./07-api-contract.spec.md) - API endpoints

### For Frontend Developers

**Reading Order**:
1. [01-overview.spec.md](./01-overview.spec.md) - System overview
2. [07-api-contract.spec.md](./07-api-contract.spec.md) - API to integrate with
3. [08-dashboard.spec.md](./08-dashboard.spec.md) - UI specification

### For DevOps/Operations

**Reading Order**:
1. [01-overview.spec.md](./01-overview.spec.md) - Architecture
2. [02-data-model.spec.md](./02-data-model.spec.md) - Database overview
3. [09-deployment.spec.md](./09-deployment.spec.md) - Setup and operations

---

## 📄 Document Index

| # | Document | Purpose | Key Topics |
|---|----------|---------|------------|
| 01 | [overview.spec.md](./01-overview.spec.md) | System overview | Architecture, workflows, tech stack |
| 02 | [data-model.spec.md](./02-data-model.spec.md) | Database design | Schema, tables, relationships, indexes |
| 03 | [cycle-detection.spec.md](./03-cycle-detection.spec.md) | Core algorithm | Recursive CTE, performance, examples |
| 04 | [referral-flow.spec.md](./04-referral-flow.spec.md) | Business process | Step-by-step referral claim flow |
| 05 | [reward-engine.spec.md](./05-reward-engine.spec.md) | Reward system | Distribution logic, configuration |
| 06 | [fraud-detection.spec.md](./06-fraud-detection.spec.md) | Security | Detection rules, flagging system |
| 07 | [api-contract.spec.md](./07-api-contract.spec.md) | API reference | Endpoints, schemas, examples |
| 08 | [dashboard.spec.md](./08-dashboard.spec.md) | Frontend spec | UI components, React structure |
| 09 | [deployment.spec.md](./09-deployment.spec.md) | Operations | Docker, setup, monitoring |

---

## 🎯 Quick Reference

### Common Tasks

**I want to understand how cycle detection works** → [03-cycle-detection.spec.md](./03-cycle-detection.spec.md)

**I need to add a new API endpoint** → [07-api-contract.spec.md](./07-api-contract.spec.md)

**I need to understand the database** → [02-data-model.spec.md](./02-data-model.spec.md)

**I need to deploy to production** → [09-deployment.spec.md](./09-deployment.spec.md)

**I want to add a new fraud rule** → [06-fraud-detection.spec.md](./06-fraud-detection.spec.md)

**I need to modify the reward percentages** → [05-reward-engine.spec.md](./05-reward-engine.spec.md)

---

## 🏗️ Architecture at a Glance

```
┌─────────────────────────────────────────────────────────────────┐
│                        REACT DASHBOARD                           │
│              (Metrics, Graph, Fraud Monitor)                     │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼ HTTP/REST
┌─────────────────────────────────────────────────────────────────┐
│                       FASTAPI BACKEND                            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │   Referral   │  │     User     │  │   Dashboard  │          │
│  │   Service    │  │    Service   │  │    Service   │          │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘          │
│         │                 │                  │                  │
│         └─────────────────┼──────────────────┘                  │
│                           │                                     │
│  ┌────────────────────────┼────────────────────────┐           │
│  │           GraphService │ FraudService          │           │
│  │  (Cycle Detection)     │ (Fraud Rules)         │           │
│  │           RewardService│ (Distribution)        │           │
│  └────────────────────────┴────────────────────────┘           │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌──────────────────┐      ┌──────────────────┐
│   PostgreSQL     │      │      Redis       │
│   (Graph + Data) │      │   (Rate Limit)   │
└──────────────────┘      └──────────────────┘
```

---

## 🔑 Key Concepts

### DAG (Directed Acyclic Graph)
- Users are **nodes**
- Referrals are **directed edges** (child → parent)
- **No cycles allowed** - this is enforced by the system

### Cycle Detection
- Uses **PostgreSQL Recursive CTE**
- **<100ms** response time guarantee
- Runs on every referral claim

### Reward Distribution
- **Multi-level** propagation
- **Configurable** percentages per level
- Default: 50% (L1), 30% (L2), 20% (L3)

### Fraud Detection
- **4 rules**: Self-referral, Cycle, Velocity, Duplicate
- **Redis-based** rate limiting
- All attempts **logged** for audit

---

## 🚀 Getting Started in 5 Minutes

```bash
# 1. Clone and start
git clone <repository>
cd referral-engine
docker compose up -d

# 2. Wait 30 seconds
docker compose ps

# 3. Verify
curl http://localhost:8000/health

# 4. Open dashboard
open http://localhost:5173

# 5. Seed data
python seed_data.py
```

---

## 📊 Project Statistics

- **Total Lines of Code**: ~3,700
- **Backend**: Python (FastAPI) - ~1,900 lines
- **Frontend**: TypeScript (React) - ~1,800 lines
- **Specs**: 9 documents - ~10,000 lines
- **Test Coverage**: Target 80%+

---

## 📝 Contributing to Documentation

When updating specs:
1. Update the relevant `.spec.md` file
2. Update this README if structure changes
3. Follow the template in each spec file:
   - Goal
   - Non-Goals
   - Detailed explanation
   - Code examples
   - Testing guidance

---

## 🔗 External Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [React Flow Documentation](https://reactflow.dev/)
- [PostgreSQL Recursive CTEs](https://www.postgresql.org/docs/current/queries-with.html)
- [SQLAlchemy Async](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)

---

## 📞 Support

For questions:
1. Check relevant spec document
2. Review API docs at `/docs` (when running)
3. Check logs: `docker compose logs`
4. See [09-deployment.spec.md](./09-deployment.spec.md) troubleshooting section

---

**Last Updated**: 2026-03-29  
**Version**: 1.0  
**Status**: Draft
