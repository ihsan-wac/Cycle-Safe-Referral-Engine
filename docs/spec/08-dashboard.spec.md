# Spec 08: Dashboard

## Metadata
- **Title**: React Dashboard UI Specification
- **Status**: Draft
- **Author**: AI Assistant
- **Date**: 2026-03-29
- **Version**: 1.0

---

## 1. Goal

Build a lightweight, functional dashboard for monitoring the referral system with real-time metrics, graph visualization, and fraud monitoring.

---

## 2. Non-Goals

- Complex data analytics or reporting
- User management interface (read-only)
- Mobile-native app (responsive web only)
- Real-time WebSocket updates (polling-based)
- Advanced graph editing capabilities

---

## 3. Technology Stack

| Component | Technology |
|-----------|------------|
| Framework | React 18+ |
| Language | TypeScript |
| Build Tool | Vite |
| Styling | Tailwind CSS |
| HTTP Client | Axios |
| State Management | React Query |
| Graph Visualization | React Flow |
| Icons | Lucide React |

---

## 4. Dashboard Layout

### 4.1 Overall Structure

```
┌─────────────────────────────────────────────────────────────────┐
│  Header (Logo, Title, Status)                                   │
├─────────────────────────────────────────────────────────────────┤
│  Navigation Tabs [Overview] [Graph View] [Fraud Monitor]       │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                    MAIN CONTENT AREA                     │   │
│  │                                                          │   │
│  │  (Switches based on active tab)                          │   │
│  │                                                          │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 4.2 Tab Structure

| Tab | Purpose |
|-----|---------|
| **Overview** | Key metrics, activity feed, fraud summary |
| **Graph View** | Interactive referral tree visualization |
| **Fraud Monitor** | Detailed fraud detection panel |

---

## 5. Components

### 5.1 MetricsPanel

**Purpose**: Display key system statistics in card format.

**Location**: `frontend/src/components/MetricsPanel.tsx`

**Layout**:
```
┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────┐
│   Users    │  │ Referrals  │  │   Fraud    │  │  Rewards   │
│            │  │            │  │            │  │            │
│   1,000    │  │    850     │  │     45     │  │  $12,500   │
│  950 active│  │ 820 valid  │  │  attempts  │  │  distributed│
└────────────┘  └────────────┘  └────────────┘  └────────────┘
```

**Props**:
```typescript
interface MetricsPanelProps {
    metrics: DashboardMetrics | null;
    loading: boolean;
}
```

**Data Source**: `GET /api/v1/dashboard/metrics`

**Refresh**: Every 30 seconds

**Code Structure**:
```typescript
export function MetricsPanel({ metrics, loading }: MetricsPanelProps) {
    if (loading) return <SkeletonCards />;
    
    const cards = [
        { title: 'Total Users', value: metrics.total_users, ... },
        { title: 'Total Referrals', value: metrics.total_referrals, ... },
        { title: 'Fraud Attempts', value: metrics.fraud_attempts, ... },
        { title: 'Rewards', value: metrics.total_rewards_distributed, ... },
    ];
    
    return (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {cards.map(card => <MetricCard key={card.title} {...card} />)}
        </div>
    );
}
```

---

### 5.2 GraphView

**Purpose**: Visualize referral tree structure using React Flow.

**Location**: `frontend/src/components/GraphView.tsx`

**Layout**:
```
┌─────────────────────────────────────────────────────────────┐
│  Referral Graph                                    [Load]   │
├─────────────────────────────────────────────────────────────┤
│  User ID: [________________]  Max Depth: [5 ▼]              │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│                    ┌─────────┐                              │
│                    │  Alice  │                              │
│                    │  $500   │                              │
│                    └────┬────┘                              │
│                         │                                   │
│                    ┌────┴────┐                              │
│                    │   Bob   │                              │
│                    │  $150   │                              │
│                    └────┬────┘                              │
│                         │                                   │
│                    ┌────┴────┐                              │
│                    │ Charlie │                              │
│                    │   $50   │                              │
│                    └─────────┘                              │
│                                                             │
├─────────────────────────────────────────────────────────────┤
│  Total Descendants: 2    Max Depth: 2                       │
└─────────────────────────────────────────────────────────────┘
```

**Features**:
- User ID input field
- Depth-limited traversal
- Interactive node expansion
- Node colors by status:
  - Green: Active
  - Red: Suspended
  - Yellow: Flagged

**Props**:
```typescript
interface GraphViewProps {
    userId?: string;
}
```

**Data Source**: `GET /api/v1/user/{id}/graph?max_depth={n}`

**Node Structure**:
```typescript
interface GraphNode {
    id: string;
    username: string;
    reward_balance: number;
    status: 'active' | 'suspended' | 'flagged';
    children: GraphNode[];
}
```

**React Flow Integration**:
```typescript
import ReactFlow, { 
    Background, 
    Controls, 
    MiniMap,
    useNodesState,
    useEdgesState 
} from 'reactflow';

function buildGraphData(graph: UserGraph): { nodes: Node[]; edges: Edge[] } {
    // Convert tree to React Flow nodes/edges
    const nodes: Node[] = [];
    const edges: Edge[] = [];
    
    // Add root node
    nodes.push({
        id: graph.user.id,
        position: { x: 0, y: 0 },
        data: { label: renderNodeLabel(graph.user) },
        style: { background: getStatusColor(graph.user.status) }
    });
    
    // Recursively add children
    function addChildren(parent: UserNode, children: UserNode[], level: number) {
        children.forEach((child, index) => {
            const x = (index - children.length/2) * 200;
            const y = level * 150;
            
            nodes.push({
                id: child.id,
                position: { x, y },
                data: { label: renderNodeLabel(child) },
                style: { background: getStatusColor(child.status) }
            });
            
            edges.push({
                id: `${parent.id}-${child.id}`,
                source: parent.id,
                target: child.id,
                type: 'smoothstep'
            });
            
            if (child.children) {
                addChildren(child, child.children, level + 1);
            }
        });
    }
    
    return { nodes, edges };
}
```

---

### 5.3 FraudPanel

**Purpose**: Display and filter fraud flags.

**Location**: `frontend/src/components/FraudPanel.tsx`

**Layout**:
```
┌─────────────────────────────────────────────────────────────┐
│  Fraud Monitoring                                    [🛡️]   │
├─────────────────────────────────────────────────────────────┤
│  ┌────────┐  ┌────────┐  ┌────────┐                        │
│  │ Total  │  │ Last   │  │  High  │                        │
│  │   45   │  │  24h: 3│  │   15   │                        │
│  └────────┘  └────────┘  └────────┘                        │
├─────────────────────────────────────────────────────────────┤
│  [All] [High] [Cycle]                                       │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────────────┐   │
│  │ ⚠️ Cycle Detected                          2m ago   │   │
│  │ Would create circular reference                    │   │
│  │ [User: abc123...] [Severity: HIGH]                 │   │
│  └─────────────────────────────────────────────────────┘   │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ ⚡ Velocity Limit                          5m ago   │   │
│  │ Exceeded 10 referrals/hour                         │   │
│  │ [User: def456...] [Severity: MEDIUM]               │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

**Features**:
- Statistics summary (total, recent, by severity)
- Filter buttons (All, High, Cycle, etc.)
- Scrollable list of flags
- Severity-based color coding

**Props**: None (self-contained)

**Data Source**: 
- `GET /api/v1/fraud/flags`
- `GET /api/v1/fraud/stats`

**Refresh**: Every 30 seconds

**Filter Logic**:
```typescript
const [filter, setFilter] = useState<'all' | 'high' | 'cycle'>('all');

const filteredFlags = filter === 'all' 
    ? flags 
    : flags.filter(f => 
        f.severity === filter || 
        f.flag_type === filter
    );
```

---

### 5.4 ActivityFeed

**Purpose**: Real-time stream of system events.

**Location**: `frontend/src/components/ActivityFeed.tsx`

**Layout**:
```
┌─────────────────────────────────────────────────────────────┐
│  Activity Feed                                              │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────────────┐   │
│  │ 👤 User registered: bob                  10s ago    │   │
│  │    New user registered                              │   │
│  └─────────────────────────────────────────────────────┘   │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ 💰 Reward distributed: $50.00 to alice   15s ago    │   │
│  │    Amount: $50, Depth: 1                            │   │
│  └─────────────────────────────────────────────────────┘   │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ ⚠️ Fraud detected: cycle                 1m ago     │   │
│  │    Type: cycle, Severity: high                      │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

**Event Types**:

| Icon | Type | Description |
|------|------|-------------|
| 👤 | user_registered | New user created |
| 💰 | reward_distributed | Reward given |
| ⚠️ | fraud_detected | Fraud flag created |
| 🔗 | referral_claimed | Referral processed |

**Data Source**: `GET /api/v1/dashboard/activity`

**Refresh**: Every 10 seconds

**Animation**: New items fade in with `animate-fade-in` class

---

## 6. Main Dashboard Page

**Location**: `frontend/src/pages/Dashboard.tsx`

**State Management**:
```typescript
function Dashboard() {
    const [metrics, setMetrics] = useState<DashboardMetrics | null>(null);
    const [activeTab, setActiveTab] = useState<'overview' | 'graph' | 'fraud'>('overview');
    const [loading, setLoading] = useState(true);
    
    // Load metrics on mount
    useEffect(() => {
        loadMetrics();
        const interval = setInterval(loadMetrics, 30000);
        return () => clearInterval(interval);
    }, []);
    
    // Tab content
    const renderContent = () => {
        switch (activeTab) {
            case 'overview':
                return (
                    <>
                        <MetricsPanel metrics={metrics} loading={loading} />
                        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                            <ActivityFeed />
                            <FraudPanel />
                        </div>
                    </>
                );
            case 'graph':
                return <GraphView />;
            case 'fraud':
                return (
                    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                        <div className="lg:col-span-2"><FraudPanel /></div>
                        <FraudRulesPanel />
                    </div>
                );
        }
    };
    
    return (
        <div className="min-h-screen bg-gray-100">
            <Header />
            <NavigationTabs activeTab={activeTab} onChange={setActiveTab} />
            <main className="max-w-7xl mx-auto px-4 py-6">
                {renderContent()}
            </main>
            <Footer />
        </div>
    );
}
```

---

## 7. API Integration

**Location**: `frontend/src/api/client.ts`

```typescript
import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

export const apiClient = axios.create({
    baseURL: API_BASE_URL,
    headers: { 'Content-Type': 'application/json' }
});

// Dashboard APIs
export const dashboardApi = {
    getMetrics: () => apiClient.get('/dashboard/metrics'),
    getActivity: (limit = 50) => apiClient.get('/dashboard/activity', { 
        params: { limit } 
    }),
};

// User APIs
export const userApi = {
    getGraph: (userId: string, maxDepth = 5) => 
        apiClient.get(`/user/${userId}/graph`, { 
            params: { max_depth: maxDepth } 
        }),
};

// Fraud APIs
export const fraudApi = {
    getFlags: (params?: { flag_type?: string; severity?: string }) =>
        apiClient.get('/fraud/flags', { params }),
    getStats: () => apiClient.get('/fraud/stats'),
};
```

---

## 8. Styling

### 8.1 Tailwind Configuration

**File**: `frontend/tailwind.config.js`

```javascript
export default {
    content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
    theme: {
        extend: {
            colors: {
                primary: {
                    50: '#eff6ff',
                    100: '#dbeafe',
                    500: '#3b82f6',
                    600: '#2563eb',
                    700: '#1d4ed8',
                },
                success: {
                    50: '#f0fdf4',
                    500: '#22c55e',
                    600: '#16a34a',
                },
                danger: {
                    50: '#fef2f2',
                    500: '#ef4444',
                    600: '#dc2626',
                },
            },
        },
    },
};
```

### 8.2 Common Classes

```css
/* Card */
.card {
    @apply bg-white rounded-lg shadow p-6;
}

/* Button Primary */
.btn-primary {
    @apply px-4 py-2 bg-primary-600 text-white rounded-lg 
           hover:bg-primary-700 disabled:opacity-50;
}

/* Badge */
.badge {
    @apply px-2 py-0.5 text-xs rounded-full;
}
.badge-high {
    @apply bg-danger-100 text-danger-700;
}
.badge-medium {
    @apply bg-warning-100 text-warning-700;
}
```

---

## 9. Testing

### 9.1 Component Tests

```typescript
// MetricsPanel.test.tsx
import { render, screen } from '@testing-library/react';
import { MetricsPanel } from './MetricsPanel';

test('renders metrics correctly', () => {
    const metrics = {
        total_users: 1000,
        total_referrals: 850,
        fraud_attempts: 45,
        total_rewards_distributed: 12500
    };
    
    render(<MetricsPanel metrics={metrics} loading={false} />);
    
    expect(screen.getByText('1,000')).toBeInTheDocument();
    expect(screen.getByText('850')).toBeInTheDocument();
});
```

### 9.2 E2E Tests

```typescript
// dashboard.spec.ts
import { test, expect } from '@playwright/test';

test('dashboard loads and shows metrics', async ({ page }) => {
    await page.goto('http://localhost:5173');
    
    await expect(page.getByText('Cycle-Safe Referral Engine')).toBeVisible();
    await expect(page.getByText('Total Users')).toBeVisible();
});
```

---

## 10. Performance Considerations

### 10.1 Optimizations

| Technique | Implementation |
|-----------|----------------|
| Polling | 30s for metrics, 10s for activity |
| Loading States | Skeleton screens while fetching |
| Memoization | `useMemo` for computed values |
| Debouncing | Input debounce for graph search |

### 10.2 Bundle Size

Target: <200KB gzipped

```bash
npm run build
npx vite-bundle-visualizer
```

---

## 11. Related Specs

- [07-api-contract.spec.md](./07-api-contract.spec.md) - API endpoints
- [09-deployment.spec.md](./09-deployment.spec.md) - Setup guide
