# Cycle-Safe Referral Engine - Integration Guide

This guide explains how to integrate the Cycle-Safe Referral Engine into your existing SaaS application.

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Integration Patterns](#integration-patterns)
3. [API Integration](#api-integration)
4. [Authentication & Authorization](#authentication--authorization)
5. [Database Integration](#database-integration)
6. [Webhook Events](#webhook-events)
7. [Frontend Integration](#frontend-integration)
8. [Deployment Options](#deployment-options)
9. [Code Examples](#code-examples)

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                    Your Existing SaaS App                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │   Your API   │  │  Your Auth   │  │   Your Database      │  │
│  │   Server     │  │   System     │  │   (Users, Products)  │  │
│  └──────┬───────┘  └──────┬───────┘  └──────────┬───────────┘  │
│         │                 │                     │              │
│         └─────────────────┴─────────────────────┘              │
│                         │                                       │
│                         ▼                                       │
│              ┌─────────────────────┐                           │
│              │  Integration Layer  │                           │
│              │  (Sync users, auth) │                           │
│              └──────────┬──────────┘                           │
└─────────────────────────┼───────────────────────────────────────┘
                          │
                          ▼ HTTP/HTTPS
┌─────────────────────────────────────────────────────────────────┐
│              Cycle-Safe Referral Engine                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │  FastAPI     │  │  PostgreSQL  │  │      Redis           │  │
│  │  Endpoints   │  │  (Referrals) │  │   (Cache/Rate Limit) │  │
│  └──────────────┘  └──────────────┘  └──────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Integration Patterns

### Pattern 1: Standalone Service (Recommended)
Deploy the referral engine as a separate service that your app communicates with via HTTP API.

**Pros:**
- No code changes to existing app database
- Independent scaling
- Easy to maintain and upgrade
- Isolated failure domain

**Cons:**
- Network latency between services
- Additional infrastructure to manage

### Pattern 2: Embedded Module
Integrate the referral engine code directly into your existing application.

**Pros:**
- Single codebase
- No network overhead
- Direct database access

**Cons:**
- Tightly coupled
- Requires code modifications
- Harder to maintain

---

## API Integration

### Base URL

```
Production: https://referrals.yourdomain.com/api/v1
Local Dev:  http://localhost:8001/api/v1
```

### Core Endpoints

#### 1. User Management

**Create a User (when user signs up in your app)**
```http
POST /api/v1/user
Content-Type: application/json

{
  "username": "johndoe",
  "email": "john@example.com"
}
```

**Response:**
```json
{
  "id": "uuid",
  "username": "johndoe",
  "email": "john@example.com",
  "reward_balance": 0,
  "status": "active",
  "created_at": "2024-01-15T10:30:00Z"
}
```

**Search Users:**
```http
GET /api/v1/user/search?q=john&limit=10
```

**Get User's Referral Graph:**
```http
GET /api/v1/user/{user_id}/graph?max_depth=5
```

#### 2. Referral Operations

**Claim a Referral (when user uses a referral code)**
```http
POST /api/v1/referral/claim
Content-Type: application/json

{
  "new_user_id": "uuid-of-new-user",
  "referrer_code": "username-of-referrer"
}
```

**Response (Success):**
```json
{
  "success": true,
  "status": "accepted",
  "message": "Referral accepted",
  "rewards_distributed": [
    {
      "user_id": "uuid",
      "username": "referrer",
      "amount": 10.00,
      "depth": 1
    }
  ],
  "flagged_as_fraud": false
}
```

**Response (Rejected - Cycle Detection):**
```json
{
  "success": false,
  "status": "rejected",
  "message": "Referral rejected: would create cycle",
  "reason": "cycle",
  "flagged_as_fraud": true
}
```

#### 3. Rewards

**Get User's Rewards:**
```http
GET /api/v1/user/{user_id}/rewards
```

**Get Reward Stats:**
```http
GET /api/v1/user/{user_id}/reward-stats
```

#### 4. Dashboard & Analytics

**Get System Metrics:**
```http
GET /api/v1/dashboard/metrics
```

**Get Activity Feed:**
```http
GET /api/v1/dashboard/activity?limit=50
```

**Get Fraud Flags:**
```http
GET /api/v1/fraud/flags?flag_type=cycle&severity=high
```

---

## Authentication & Authorization

### Option 1: API Key Authentication

Add API key header to all requests:

```http
GET /api/v1/user/search?q=john
X-API-Key: your-api-key-here
```

**To implement in the referral engine:**

Add to `backend/app/core/config.py`:
```python
class Settings(BaseSettings):
    # ... existing config
    API_KEY: str = "your-secret-api-key"
```

Add middleware to `backend/app/main.py`:
```python
from fastapi import Security, HTTPException
from fastapi.security import APIKeyHeader

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

async def verify_api_key(api_key: str = Security(api_key_header)):
    if api_key != settings.API_KEY:
        raise HTTPException(status_code=403, detail="Invalid API Key")
    return api_key

# Apply to all routes
app = FastAPI(dependencies=[Security(verify_api_key)])
```

### Option 2: JWT Token Authentication

If your existing app uses JWT, you can validate tokens in the referral engine.

```python
from jose import JWTError, jwt

async def verify_token(token: str = Security(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401)
        return user_id
    except JWTError:
        raise HTTPException(status_code=401)
```

### Option 3: Internal Network Only

Deploy referral engine in private network, only accessible from your app servers.

```yaml
# docker-compose.yml
services:
  backend:
    # ...
    networks:
      - internal  # Only internal services can access
    # No ports exposed externally
```

---

## Database Integration

### Option 1: Separate Database (Recommended)
Keep referral data isolated. Sync only necessary user data.

**Sync Strategy:**
```python
# In your existing app, when user is created:
def create_user_in_your_app(username, email):
    # 1. Create in your database
    user = YourUser.objects.create(username=username, email=email)
    
    # 2. Sync to referral engine
    response = httpx.post(
        "http://referral-engine:8000/api/v1/user",
        json={"username": username, "email": email}
    )
    referral_user_id = response.json()["id"]
    
    # 3. Store mapping if needed
    user.referral_engine_id = referral_user_id
    user.save()
```

### Option 2: Shared Database
Add referral tables to your existing database.

**Migration Path:**
```python
# Run referral engine migrations on your database
# alembic upgrade head

# Or manually create tables:
from app.models.user import User
from app.models.referral import Referral
from app.models.reward import Reward

# These will use the same database as your app
```

---

## Webhook Events

Configure webhooks to receive real-time updates from the referral engine.

### Setup

Add webhook URL configuration:

```python
# backend/app/core/config.py
WEBHOOK_URL: str = "https://yourapp.com/webhooks/referral"
WEBHOOK_SECRET: str = "webhook-signing-secret"
```

### Events

#### referral.claimed
```json
{
  "event": "referral.claimed",
  "timestamp": "2024-01-15T10:30:00Z",
  "data": {
    "new_user_id": "uuid",
    "referrer_id": "uuid",
    "status": "accepted",
    "rewards": [
      {"user_id": "uuid", "amount": 10.00}
    ]
  }
}
```

#### fraud.detected
```json
{
  "event": "fraud.detected",
  "timestamp": "2024-01-15T10:30:00Z",
  "data": {
    "user_id": "uuid",
    "flag_type": "cycle",
    "severity": "high",
    "reason": "Circular referral detected"
  }
}
```

#### reward.distributed
```json
{
  "event": "reward.distributed",
  "timestamp": "2024-01-15T10:30:00Z",
  "data": {
    "user_id": "uuid",
    "amount": 10.00,
    "referral_id": "uuid",
    "depth": 1
  }
}
```

### Webhook Handler in Your App

```python
# Python/Flask example
from flask import Flask, request, jsonify
import hmac
import hashlib

app = Flask(__name__)

@app.route('/webhooks/referral', methods=['POST'])
def handle_referral_webhook():
    # Verify signature
    signature = request.headers.get('X-Webhook-Signature')
    expected = hmac.new(
        WEBHOOK_SECRET.encode(),
        request.data,
        hashlib.sha256
    ).hexdigest()
    
    if not hmac.compare_digest(signature, expected):
        return jsonify({"error": "Invalid signature"}), 401
    
    event = request.json
    
    if event['event'] == 'referral.claimed':
        # Update user's referral status
        user_id = event['data']['new_user_id']
        # Your logic here
        
    elif event['event'] == 'reward.distributed':
        # Credit reward to user's account
        user_id = event['data']['user_id']
        amount = event['data']['amount']
        # Your logic here
        
    elif event['event'] == 'fraud.detected':
        # Flag user for review
        user_id = event['data']['user_id']
        # Your logic here
    
    return jsonify({"status": "ok"})
```

---

## Frontend Integration

### Option 1: iFrame/Widget

Embed the referral dashboard in your app:

```html
<iframe 
  src="http://localhost:5173?token=JWT_TOKEN" 
  style="width: 100%; height: 800px; border: none;">
</iframe>
```

### Option 2: API Integration

Build your own UI using the API:

```javascript
// React example
import { useState, useEffect } from 'react';

function ReferralWidget({ userId }) {
  const [referralData, setReferralData] = useState(null);
  
  useEffect(() => {
    fetch(`http://referral-engine:8000/api/v1/user/${userId}/graph`)
      .then(res => res.json())
      .then(data => setReferralData(data));
  }, [userId]);
  
  return (
    <div>
      <h2>Your Referrals</h2>
      <p>Total Descendants: {referralData?.total_descendants}</p>
      {/* Your custom UI */}
    </div>
  );
}
```

### Option 3: Referral Code Input

Add referral code input to your signup form:

```jsx
function SignupForm() {
  const [referralCode, setReferralCode] = useState('');
  
  const handleSubmit = async (userData) => {
    // 1. Create user in your app
    const user = await createUserInYourApp(userData);
    
    // 2. Create user in referral engine
    const referralUser = await fetch('/api/v1/user', {
      method: 'POST',
      body: JSON.stringify({
        username: userData.username,
        email: userData.email
      })
    }).then(r => r.json());
    
    // 3. Claim referral if code provided
    if (referralCode) {
      await fetch('/api/v1/referral/claim', {
        method: 'POST',
        body: JSON.stringify({
          new_user_id: referralUser.id,
          referrer_code: referralCode
        })
      });
    }
  };
  
  return (
    <form onSubmit={handleSubmit}>
      {/* Your form fields */}
      <input
        type="text"
        placeholder="Referral Code (optional)"
        value={referralCode}
        onChange={e => setReferralCode(e.target.value)}
      />
    </form>
  );
}
```

---

## Deployment Options

### Docker Compose (Single Server)

```yaml
version: '3.8'

services:
  # Your existing app
  your-app:
    image: your-app:latest
    ports:
      - "3000:3000"
    networks:
      - app-network

  # Referral Engine
  referral-backend:
    image: referral-engine-backend:latest
    environment:
      DATABASE_URL: postgresql+asyncpg://postgres:pass@referral-db:5432/referral_db
      REDIS_URL: redis://referral-redis:6379/0
      API_KEY: ${REFERRAL_API_KEY}
    networks:
      - app-network
    # No external port - internal only

  referral-frontend:
    image: referral-engine-frontend:latest
    environment:
      VITE_API_URL: http://referral-backend:8000/api/v1
    networks:
      - app-network

  referral-db:
    image: postgres:15-alpine
    volumes:
      - referral_data:/var/lib/postgresql/data
    networks:
      - app-network

  referral-redis:
    image: redis:7-alpine
    networks:
      - app-network

volumes:
  referral_data:

networks:
  app-network:
```

### Kubernetes

```yaml
# referral-backend-deployment.yaml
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
        image: your-registry/referral-backend:latest
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: referral-secrets
              key: database-url
        - name: API_KEY
          valueFrom:
            secretKeyRef:
              name: referral-secrets
              key: api-key
---
apiVersion: v1
kind: Service
metadata:
  name: referral-backend
spec:
  selector:
    app: referral-backend
  ports:
  - port: 8000
    targetPort: 8000
  type: ClusterIP  # Internal only
```

---

## Code Examples

### Python/Django Integration

```python
# referrals/client.py
import httpx
from django.conf import settings

class ReferralEngineClient:
    def __init__(self):
        self.base_url = settings.REFERRAL_ENGINE_URL
        self.api_key = settings.REFERRAL_API_KEY
        self.client = httpx.Client(
            base_url=self.base_url,
            headers={"X-API-Key": self.api_key}
        )
    
    def create_user(self, username: str, email: str) -> dict:
        """Sync user creation to referral engine."""
        response = self.client.post("/user", json={
            "username": username,
            "email": email
        })
        response.raise_for_status()
        return response.json()
    
    def claim_referral(self, user_id: str, referrer_code: str) -> dict:
        """Claim a referral for a user."""
        response = self.client.post("/referral/claim", json={
            "new_user_id": user_id,
            "referrer_code": referrer_code
        })
        return response.json()
    
    def get_user_graph(self, user_id: str) -> dict:
        """Get user's referral graph."""
        response = self.client.get(f"/user/{user_id}/graph")
        response.raise_for_status()
        return response.json()

# Django signals for auto-sync
from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import User

@receiver(post_save, sender=User)
def sync_user_to_referral_engine(sender, instance, created, **kwargs):
    if created:
        client = ReferralEngineClient()
        referral_user = client.create_user(
            username=instance.username,
            email=instance.email
        )
        instance.referral_engine_id = referral_user['id']
        instance.save()
```

### Node.js/Express Integration

```javascript
// referrals/client.js
const axios = require('axios');

class ReferralEngineClient {
  constructor() {
    this.client = axios.create({
      baseURL: process.env.REFERRAL_ENGINE_URL,
      headers: {
        'X-API-Key': process.env.REFERRAL_API_KEY
      }
    });
  }

  async createUser(username, email) {
    const response = await this.client.post('/user', {
      username,
      email
    });
    return response.data;
  }

  async claimReferral(userId, referrerCode) {
    const response = await this.client.post('/referral/claim', {
      new_user_id: userId,
      referrer_code: referrerCode
    });
    return response.data;
  }

  async getUserGraph(userId) {
    const response = await this.client.get(`/user/${userId}/graph`);
    return response.data;
  }
}

// Middleware for auto-sync
async function syncUserToReferralEngine(req, res, next) {
  const originalSend = res.send;
  
  res.send = async function(data) {
    if (req.path === '/api/users' && req.method === 'POST') {
      const client = new ReferralEngineClient();
      const user = JSON.parse(data);
      
      try {
        const referralUser = await client.createUser(
          user.username,
          user.email
        );
        user.referralEngineId = referralUser.id;
        
        // Store mapping in your database
        await db.users.update(user.id, {
          referral_engine_id: referralUser.id
        });
      } catch (error) {
        console.error('Failed to sync to referral engine:', error);
      }
    }
    
    originalSend.call(this, JSON.stringify(user));
  };
  
  next();
}
```

---

## Configuration Reference

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | Required |
| `REDIS_URL` | Redis connection string | Required |
| `API_KEY` | API authentication key | None |
| `WEBHOOK_URL` | Your app's webhook endpoint | None |
| `WEBHOOK_SECRET` | Webhook signing secret | None |
| `REWARD_LEVELS` | JSON array of reward percentages | `[20, 10, 5]` |
| `VELOCITY_LIMIT` | Max referrals per hour | `10` |
| `CORS_ORIGINS` | Allowed frontend origins | `["*"]` |

### Reward Configuration

Configure multi-level rewards in `backend/app/core/config.py`:

```python
REWARD_LEVELS = [20, 10, 5]  # Level 1: 20%, Level 2: 10%, Level 3: 5%
MAX_REWARD_DEPTH = 3
```

---

## Testing Your Integration

### 1. Health Check
```bash
curl http://referral-engine:8000/health
```

### 2. Create Test User
```bash
curl -X POST http://referral-engine:8000/api/v1/user \
  -H "Content-Type: application/json" \
  -d '{"username": "test", "email": "test@example.com"}'
```

### 3. Test Referral Chain
```bash
# Create referrer
curl -X POST http://referral-engine:8000/api/v1/user \
  -d '{"username": "referrer", "email": "ref@example.com"}'

# Create referred user
curl -X POST http://referral-engine:8000/api/v1/user \
  -d '{"username": "referred", "email": "new@example.com"}'

# Claim referral
curl -X POST http://referral-engine:8000/api/v1/referral/claim \
  -d '{"new_user_id": "<referred-id>", "referrer_code": "referrer"}'
```

---

## Troubleshooting

### Common Issues

**Connection Refused**
- Check if referral engine is running
- Verify network connectivity between services
- Check firewall rules

**Authentication Errors**
- Verify API key is correct
- Check API key header name (`X-API-Key`)
- Ensure API key is configured in both services

**Database Errors**
- Check PostgreSQL is running
- Verify `DATABASE_URL` format
- Ensure migrations are applied

**Cycle Detection Not Working**
- Verify PostgreSQL version (13+ required for recursive CTEs)
- Check database indexes are created
- Review cycle detection logs

---

## Support

For issues or questions:
1. Check the logs: `docker compose logs -f backend`
2. Review API docs: http://localhost:8001/docs
3. Enable debug mode: `DEBUG=true` environment variable
