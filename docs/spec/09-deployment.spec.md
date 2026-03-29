# Spec 09: Deployment and Setup

## Metadata
- **Title**: Deployment, Installation, and Operations Guide
- **Status**: Draft
- **Author**: AI Assistant
- **Date**: 2026-03-29
- **Version**: 1.0

---

## 1. Goal

Provide comprehensive instructions for deploying, configuring, and operating the Cycle-Safe Referral Engine in various environments.

---

## 2. Prerequisites

### 2.1 System Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| CPU | 2 cores | 4 cores |
| RAM | 4 GB | 8 GB |
| Disk | 20 GB | 50 GB SSD |
| Network | 100 Mbps | 1 Gbps |

### 2.2 Software Requirements

- Docker 24.0+
- Docker Compose 2.20+
- Git 2.40+
- (Optional) Python 3.11+ for local development
- (Optional) Node.js 20+ for frontend development

### 2.3 External Services

- PostgreSQL 15+
- Redis 7+

---

## 3. Quick Start (Docker)

### 3.1 Clone and Launch

```bash
# 1. Clone the repository
git clone <repository-url>
cd referral-engine

# 2. Start all services
docker compose up -d

# 3. Wait for services to be healthy (30-60 seconds)
docker compose ps

# 4. Verify services are running
curl http://localhost:8000/health
```

### 3.2 Access Points

| Service | URL | Description |
|---------|-----|-------------|
| Dashboard | http://localhost:5173 | React frontend |
| API Docs | http://localhost:8000/docs | Swagger UI |
| Health | http://localhost:8000/health | Health check |
| API Base | http://localhost:8000/api/v1 | REST API |

### 3.3 Seed Sample Data

```bash
# Install Python dependencies for seed script
pip install httpx

# Run seed script
python seed_data.py
```

This creates:
- Sample users (Alice, Bob, Charlie, etc.)
- Referral relationships
- Reward records
- Test cycle detection scenarios

---

## 4. Docker Services

### 4.1 Service Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    Docker Compose Network                        │
│                                                                  │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐        │
│  │  Frontend   │◄──►│   Backend   │◄──►│  PostgreSQL │        │
│  │  Port 5173  │    │  Port 8000  │    │  Port 5432  │        │
│  └─────────────┘    └──────┬──────┘    └─────────────┘        │
│                            │                                     │
│                            ▼                                     │
│                     ┌─────────────┐                             │
│                     │    Redis    │                             │
│                     │  Port 6379  │                             │
│                     └─────────────┘                             │
└─────────────────────────────────────────────────────────────────┘
```

### 4.2 Service Configuration

**File**: `docker compose.yml`

```yaml
version: '3.8'

services:
  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: referral_db
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 5s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 5s
      retries: 5

  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    environment:
      DATABASE_URL: postgresql+asyncpg://postgres:postgres@postgres:5432/referral_db
      REDIS_URL: redis://redis:6379/0
      DEBUG: "true"
    ports:
      - "8000:8000"
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    volumes:
      - ./backend:/app
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    environment:
      VITE_API_URL: http://localhost:8000/api/v1
    ports:
      - "5173:5173"
    depends_on:
      - backend
    volumes:
      - ./frontend:/app
      - /app/node_modules
    command: npm run dev -- --host

volumes:
  postgres_data:
  redis_data:
```

### 4.3 Managing Services

```bash
# Start all services
docker compose up -d

# View logs
docker compose logs -f

# View specific service logs
docker compose logs -f backend

# Stop all services
docker compose down

# Stop and remove volumes (WARNING: deletes data)
docker compose down -v

# Restart a service
docker compose restart backend

# Scale backend (multiple instances)
docker compose up -d --scale backend=3
```

---

## 5. Backend Development Setup

### 5.1 Local Python Setup

```bash
cd backend

# Install Poetry if not installed
curl -sSL https://install.python-poetry.org | python3 -

# Install dependencies
poetry install

# Copy environment file
cp .env.example .env

# Edit .env with your settings
nano .env
```

### 5.2 Environment Variables

**File**: `backend/.env`

```bash
# Database (required)
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/referral_db

# Redis (required)
REDIS_URL=redis://localhost:6379/0

# App settings
DEBUG=true
APP_NAME="Cycle-Safe Referral Engine"

# Referral settings
REFERRAL_VELOCITY_LIMIT=10
REFERRAL_MAX_DEPTH=3
REFERRAL_REWARD_PERCENTAGES=[50.0, 30.0, 20.0]
REFERRAL_BASE_REWARD=100.0

# CORS (frontend URL)
CORS_ORIGINS=["http://localhost:5173", "http://localhost:3000"]
```

### 5.3 Running Locally

```bash
# Activate virtual environment
poetry shell

# Start development server
uvicorn app.main:app --reload --port 8000

# Or with Poetry
poetry run uvicorn app.main:app --reload --port 8000
```

### 5.4 Database Migrations

```bash
# Create migration
alembic revision --autogenerate -m "description"

# Run migrations
alembic upgrade head

# Rollback one migration
alembic downgrade -1

# View current version
alembic current
```

---

## 6. Frontend Development Setup

### 6.1 Local Node.js Setup

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

### 6.2 Environment Variables

**File**: `frontend/.env.local`

```bash
# API URL
VITE_API_URL=http://localhost:8000/api/v1
```

### 6.3 Build for Production

```bash
# Build
npm run build

# Preview production build
npm run preview
```

---

## 7. Testing

### 7.1 Backend Tests

```bash
cd backend

# Run all tests
poetry run pytest

# Run with coverage
poetry run pytest --cov=app --cov-report=html

# Run specific test file
poetry run pytest tests/test_cycle_detection.py -v

# Run with watch mode
poetry run pytest -f
```

### 7.2 Frontend Tests

```bash
cd frontend

# Run tests
npm test

# Run with coverage
npm run test:coverage

# Run E2E tests
npm run test:e2e
```

### 7.3 Integration Testing

```bash
# Start services
docker compose up -d

# Run seed data
python seed_data.py

# Test API endpoints
curl http://localhost:8000/api/v1/dashboard/metrics
```

---

## 8. Production Deployment

### 8.1 Production Considerations

| Aspect | Development | Production |
|--------|-------------|------------|
| DEBUG | true | false |
| Workers | 1 | 4+ |
| Database | Local container | Managed service |
| Redis | Local container | Managed service |
| SSL | None | Required |
| Logs | Console | Structured JSON |
| Monitoring | Basic | Full observability |

### 8.2 Environment Variables (Production)

```bash
# Database (use connection string from provider)
DATABASE_URL=postgresql+asyncpg://user:pass@prod-db-host:5432/referral_db

# Redis (use connection string from provider)
REDIS_URL=redis://prod-redis-host:6379/0

# Security
DEBUG=false
SECRET_KEY=your-random-secret-key-here
CORS_ORIGINS=["https://yourdomain.com"]

# Performance
WORKERS=4
MAX_CONNECTIONS=100
```

### 8.3 Docker Production Build

**Backend Dockerfile**:
```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
RUN pip install poetry
COPY pyproject.toml poetry.lock ./
RUN poetry config virtualenvs.create false \
    && poetry install --no-dev

# Copy application
COPY . .

# Run with multiple workers
CMD ["gunicorn", "-w", "4", "-k", "uvicorn.workers.UvicornWorker", "app.main:app"]
```

### 8.4 Kubernetes Deployment (Example)

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: referral-backend
spec:
  replicas: 3
  selector:
    matchLabels:
      app: referral-backend
  template:
    metadata:
      labels:
        app: referral-backend
    spec:
      containers:
      - name: backend
        image: referral-engine/backend:latest
        ports:
        - containerPort: 8000
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: db-secret
              key: url
```

---

## 9. Monitoring and Logging

### 9.1 Health Checks

```bash
# Application health
curl http://localhost:8000/health

# Database health
docker compose exec postgres pg_isready -U postgres

# Redis health
docker compose exec redis redis-cli ping
```

### 9.2 Log Locations

| Service | Log Location |
|---------|--------------|
| Backend | `docker compose logs backend` |
| Frontend | Browser console |
| PostgreSQL | `docker compose logs postgres` |
| Redis | `docker compose logs redis` |

### 9.3 Structured Logging

Backend uses JSON structured logging:

```json
{
    "timestamp": "2026-03-29T12:00:00Z",
    "level": "INFO",
    "message": "Referral accepted",
    "user_id": "uuid",
    "referrer_id": "uuid",
    "processing_time_ms": 45.2
}
```

---

## 10. Backup and Recovery

### 10.1 Database Backup

```bash
# Backup PostgreSQL
docker compose exec postgres pg_dump -U postgres referral_db > backup.sql

# Restore PostgreSQL
docker compose exec -T postgres psql -U postgres referral_db < backup.sql
```

### 10.2 Automated Backups

```bash
# Add to crontab (daily at 2 AM)
0 2 * * * cd /path/to/referral-engine && docker compose exec -T postgres pg_dump -U postgres referral_db > backups/backup_$(date +\%Y\%m\%d).sql
```

### 10.3 Disaster Recovery

1. Stop services: `docker compose down`
2. Restore database from backup
3. Restart services: `docker compose up -d`
4. Verify: `curl http://localhost:8000/health`

---

## 11. Troubleshooting

### 11.1 Common Issues

**Issue**: Backend fails to connect to database
```
Error: Connection refused to postgres:5432
```
**Solution**:
```bash
# Check if postgres is running
docker compose ps

# Restart postgres
docker compose restart postgres

# Check logs
docker compose logs postgres
```

**Issue**: Port already in use
```
Error: bind: address already in use
```
**Solution**:
```bash
# Find process using port
lsof -i :8000

# Kill process or change port in docker compose.yml
```

**Issue**: Cycle detection slow
```
Warning: Cycle detection took 150ms
```
**Solution**:
- Check database indexes
- Analyze query performance
- Consider adding connection pooling

### 11.2 Debug Mode

```bash
# Enable debug logging
DEBUG=true docker compose up

# Access database directly
docker compose exec postgres psql -U postgres -d referral_db

# Access Redis directly
docker compose exec redis redis-cli
```

---

## 12. Security Checklist

- [ ] Change default database passwords
- [ ] Use HTTPS in production
- [ ] Enable CORS only for specific origins
- [ ] Set strong SECRET_KEY
- [ ] Regular security updates
- [ ] Database access restricted
- [ ] Redis not exposed to public
- [ ] Logs don't contain sensitive data

---

## 13. Performance Tuning

### 13.1 Database Optimization

```sql
-- Analyze tables for query planner
ANALYZE users;
ANALYZE referral_edges;
ANALYZE rewards;

-- Check for slow queries
SELECT query, mean_exec_time 
FROM pg_stat_statements 
ORDER BY mean_exec_time DESC 
LIMIT 10;
```

### 13.2 Connection Pooling

```python
# In database configuration
engine = create_async_engine(
    DATABASE_URL,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True
)
```

---

## 14. Related Specs

- [01-overview.spec.md](./01-overview.spec.md) - System overview
- [07-api-contract.spec.md](./07-api-contract.spec.md) - API documentation
