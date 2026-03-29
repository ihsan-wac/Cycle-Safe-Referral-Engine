# Cycle-Safe Referral Engine - Dashboard

React-based monitoring dashboard for the referral system.

## Features

- **Metrics Panel**: Real-time system statistics
- **Graph Visualization**: Interactive referral tree using React Flow
- **Fraud Monitoring**: Live fraud detection alerts
- **Activity Feed**: Real-time event stream

## Setup

```bash
# Install dependencies
npm install

# Start development server
npm run dev
```

The dashboard will be available at http://localhost:5173

## Building for Production

```bash
npm run build
```

## Dashboard Components

### Metrics Panel
Displays key statistics:
- Total users, active/suspended counts
- Valid vs rejected referrals
- Fraud attempts counter
- Total rewards distributed

### Graph View
- Visualize referral trees
- Interactive node exploration
- Depth-limited traversal (configurable)

### Fraud Panel
- Real-time fraud flag listing
- Severity filtering
- Statistics by type and severity

### Activity Feed
- Live event stream
- User registrations
- Reward distributions
- Fraud detections
