import { useEffect, useState } from 'react';
import { Activity, GitBranch, Shield, Users, TestTube } from 'lucide-react';
import { dashboardApi } from '../api/client';
import { ActivityFeed, FraudPanel, GraphView, MetricsPanel, TestReferralPanel } from '../components';
import type { DashboardMetrics } from '../types';

export function Dashboard() {
  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'overview' | 'graph' | 'fraud' | 'test'>('overview');

  useEffect(() => {
    loadMetrics();
    const interval = setInterval(loadMetrics, 30000); // Refresh every 30s
    return () => clearInterval(interval);
  }, []);

  const loadMetrics = async () => {
    try {
      const response = await dashboardApi.getMetrics();
      setMetrics(response.data);
    } catch (err) {
      console.error('Failed to load metrics:', err);
    } finally {
      setLoading(false);
    }
  };

  const tabs = [
    { id: 'overview', label: 'Overview', icon: Activity },
    { id: 'graph', label: 'Graph View', icon: GitBranch },
    { id: 'fraud', label: 'Fraud Monitor', icon: Shield },
    { id: 'test', label: 'Test Referral', icon: TestTube },
  ] as const;

  return (
    <div className="min-h-screen bg-gray-100">
      {/* Header */}
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-primary-100 rounded-lg">
                <Users className="w-6 h-6 text-primary-600" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-gray-900">
                  Cycle-Safe Referral Engine
                </h1>
                <p className="text-sm text-gray-500">
                  DAG-enforced referral system with real-time cycle detection
                </p>
              </div>
            </div>
            <div className="flex items-center gap-4">
              <div className="text-right">
                <div className="text-sm font-medium text-gray-600">
                  API Status
                </div>
                <div className="flex items-center gap-1 text-success-600">
                  <span className="w-2 h-2 bg-success-500 rounded-full animate-pulse" />
                  <span className="text-sm">Online</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* Navigation Tabs */}
      <div className="bg-white border-b">
        <div className="max-w-7xl mx-auto px-4">
          <nav className="flex gap-1">
            {tabs.map((tab) => {
              const Icon = tab.icon;
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`flex items-center gap-2 px-4 py-3 text-sm font-medium border-b-2 transition-colors ${
                    activeTab === tab.id
                      ? 'border-primary-500 text-primary-600'
                      : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  {tab.label}
                </button>
              );
            })}
          </nav>
        </div>
      </div>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 py-6">
        {activeTab === 'overview' && (
          <div className="space-y-6">
            {/* Metrics */}
            <MetricsPanel metrics={metrics} loading={loading} />

            {/* Activity & Fraud Grid */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <ActivityFeed />
              <FraudPanel />
            </div>
          </div>
        )}

        {activeTab === 'graph' && (
          <div className="space-y-6">
            <GraphView />
          </div>
        )}

        {activeTab === 'test' && (
          <div className="max-w-2xl mx-auto">
            <TestReferralPanel />
          </div>
        )}

        {activeTab === 'fraud' && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2">
              <FraudPanel />
            </div>
            <div className="bg-white rounded-lg shadow p-6">
              <h3 className="font-semibold text-gray-800 mb-4">Fraud Detection Rules</h3>
              <div className="space-y-4">
                <div className="p-3 bg-danger-50 rounded-lg">
                  <div className="font-medium text-danger-700">Cycle Detection</div>
                  <p className="text-sm text-danger-600 mt-1">
                    Prevents circular referrals using recursive CTE path checking
                  </p>
                </div>
                <div className="p-3 bg-warning-50 rounded-lg">
                  <div className="font-medium text-warning-700">Self-Referral</div>
                  <p className="text-sm text-warning-600 mt-1">
                    Blocks users from referring themselves
                  </p>
                </div>
                <div className="p-3 bg-primary-50 rounded-lg">
                  <div className="font-medium text-primary-700">Velocity Limit</div>
                  <p className="text-sm text-primary-600 mt-1">
                    Max 10 referrals per hour per user
                  </p>
                </div>
                <div className="p-3 bg-gray-50 rounded-lg">
                  <div className="font-medium text-gray-700">Duplicate Detection</div>
                  <p className="text-sm text-gray-600 mt-1">
                    Prevents users from having multiple referrers
                  </p>
                </div>
              </div>
            </div>
          </div>
        )}
      </main>

      {/* Footer */}
      <footer className="bg-white border-t mt-12">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between text-sm text-gray-500">
            <p>Cycle-Safe Referral Engine v0.1.0</p>
            <p>Built with FastAPI + React + PostgreSQL</p>
          </div>
        </div>
      </footer>
    </div>
  );
}
