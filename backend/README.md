# Cycle-Safe Referral Engine - Backend

FastAPI backend for the graph-based referral system with DAG enforcement.

## Features

- **Cycle Detection**: <100ms real-time DAG validation using PostgreSQL recursive CTEs
- **Fraud Detection**: Self-referral, velocity limits, duplicate detection
- **Reward Engine**: Multi-level reward propagation (configurable depth)
- **Graph Analytics**: Full ancestor/descendant traversal
- **Dashboard API**: Metrics and activity feed

## Setup

### Prerequisites

- Python 3.11+
- PostgreSQL 15+
- Redis 7+

### Installation

```bash
# Install dependencies
poetry install

# Copy environment file
cp .env.example .env

# Update .env with your database credentials

# Run migrations
alembic upgrade head

# Start the server
poetry run uvicorn app.main:app --reload
```

### Docker Setup

```bash
docker compose up -d
```

## API Documentation

Once running, API docs are available at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Key Endpoints

| Endpoint | Description |
|----------|-------------|
| `POST /api/v1/referral/claim` | Claim a referral with cycle detection |
| `GET /api/v1/user/{id}/graph` | Get user's referral tree |
| `GET /api/v1/dashboard/metrics` | System metrics |
| `GET /api/v1/fraud/flags` | Fraud flags |

## Testing

```bash
# Run tests
pytest

# With coverage
pytest --cov=app --cov-report=html
```

## Architecture

### Cycle Detection Algorithm

Uses PostgreSQL recursive CTE for efficient path existence checking:

```sql
WITH RECURSIVE ancestor_path AS (
    SELECT id, referrer_id, 1 as depth
    FROM users WHERE id = :referrer_id
    
    UNION ALL
    
    SELECT u.id, u.referrer_id, ap.depth + 1
    FROM users u
    INNER JOIN ancestor_path ap ON u.id = ap.referrer_id
    WHERE ap.depth < 100
)
SELECT EXISTS(SELECT 1 FROM ancestor_path WHERE id = :new_user_id);
```

This ensures O(depth) complexity and <100ms response time.

### Reward Propagation

Rewards flow upward through the chain with configurable percentages:
- Level 1 (direct referrer): 50%
- Level 2: 30%
- Level 3: 20%
