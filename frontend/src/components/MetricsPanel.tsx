import { Activity, AlertTriangle, DollarSign, Users } from 'lucide-react';
import type { DashboardMetrics } from '../types';

interface MetricsPanelProps {
  metrics: DashboardMetrics | null;
  loading: boolean;
}

export function MetricsPanel({ metrics, loading }: MetricsPanelProps) {
  if (loading) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 animate-pulse">
        {[...Array(4)].map((_, i) => (
          <div key={i} className="bg-gray-100 rounded-lg p-6 h-32" />
        ))}
      </div>
    );
  }

  if (!metrics) return null;

  const cards = [
    {
      title: 'Total Users',
      value: metrics.total_users.toLocaleString(),
      subtext: `${metrics.active_users} active, ${metrics.suspended_users} suspended`,
      icon: Users,
      color: 'primary',
    },
    {
      title: 'Total Referrals',
      value: metrics.total_referrals.toLocaleString(),
      subtext: `${metrics.valid_referrals} valid, ${metrics.rejected_referrals} rejected`,
      icon: Activity,
      color: 'success',
    },
    {
      title: 'Fraud Attempts',
      value: metrics.fraud_attempts.toLocaleString(),
      subtext: 'Blocked by system',
      icon: AlertTriangle,
      color: 'danger',
    },
    {
      title: 'Rewards Distributed',
      value: `$${metrics.total_rewards_distributed.toLocaleString()}`,
      subtext: `Avg response: ${metrics.avg_response_time_ms.toFixed(1)}ms`,
      icon: DollarSign,
      color: 'primary',
    },
  ];

  const colorClasses: Record<string, { bg: string; text: string; icon: string }> = {
    primary: { bg: 'bg-primary-50', text: 'text-primary-600', icon: 'text-primary-500' },
    success: { bg: 'bg-success-50', text: 'text-success-600', icon: 'text-success-500' },
    danger: { bg: 'bg-danger-50', text: 'text-danger-600', icon: 'text-danger-500' },
  };

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
      {cards.map((card) => {
        const colors = colorClasses[card.color];
        const Icon = card.icon;
        return (
          <div key={card.title} className="bg-white rounded-lg shadow p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">{card.title}</p>
                <p className={`text-2xl font-bold ${colors.text} mt-1`}>
                  {card.value}
                </p>
                <p className="text-xs text-gray-500 mt-1">{card.subtext}</p>
              </div>
              <div className={`p-3 rounded-lg ${colors.bg}`}>
                <Icon className={`w-6 h-6 ${colors.icon}`} />
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}
