import { useEffect, useState } from 'react';
import { AlertTriangle, Shield, ShieldAlert, ShieldCheck } from 'lucide-react';
import { fraudApi } from '../api/client';
import type { FraudFlag } from '../types';

export function FraudPanel() {
  const [flags, setFlags] = useState<FraudFlag[]>([]);
  const [stats, setStats] = useState<{
    total_flags: number;
    by_type: Record<string, number>;
    by_severity: Record<string, number>;
    recent_24h: number;
  } | null>(null);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<string>('all');

  useEffect(() => {
    loadData();
    const interval = setInterval(loadData, 30000); // Refresh every 30s
    return () => clearInterval(interval);
  }, []);

  const loadData = async () => {
    try {
      const [flagsRes, statsRes] = await Promise.all([
        fraudApi.getFlags({ limit: 20 }),
        fraudApi.getStats(),
      ]);
      setFlags(flagsRes.data.flags);
      setStats(statsRes.data);
    } catch (err) {
      console.error('Failed to load fraud data:', err);
    } finally {
      setLoading(false);
    }
  };

  const getSeverityIcon = (severity: string) => {
    switch (severity) {
      case 'high':
        return <ShieldAlert className="w-5 h-5 text-danger-500" />;
      case 'medium':
        return <AlertTriangle className="w-5 h-5 text-warning-500" />;
      default:
        return <Shield className="w-5 h-5 text-primary-500" />;
    }
  };

  const getSeverityClass = (severity: string) => {
    switch (severity) {
      case 'high':
        return 'bg-danger-50 text-danger-700 border-danger-200';
      case 'medium':
        return 'bg-warning-50 text-warning-700 border-warning-200';
      default:
        return 'bg-primary-50 text-primary-700 border-primary-200';
    }
  };

  const filteredFlags = filter === 'all' 
    ? flags 
    : flags.filter(f => f.severity === filter || f.flag_type === filter);

  if (loading) {
    return (
      <div className="bg-white rounded-lg shadow p-6 animate-pulse">
        <div className="h-6 bg-gray-200 rounded w-1/3 mb-4" />
        <div className="space-y-3">
          {[...Array(5)].map((_, i) => (
            <div key={i} className="h-16 bg-gray-100 rounded" />
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-lg shadow">
      <div className="p-4 border-b">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold text-gray-800">Fraud Monitoring</h2>
            <p className="text-sm text-gray-500">Detected fraud attempts and flags</p>
          </div>
          <ShieldCheck className="w-6 h-6 text-success-500" />
        </div>
      </div>

      {stats && (
        <div className="p-4 bg-gray-50 grid grid-cols-3 gap-4 text-center">
          <div>
            <div className="text-2xl font-bold text-gray-800">{stats.total_flags}</div>
            <div className="text-xs text-gray-500">Total Flags</div>
          </div>
          <div>
            <div className="text-2xl font-bold text-danger-600">{stats.recent_24h}</div>
            <div className="text-xs text-gray-500">Last 24h</div>
          </div>
          <div>
            <div className="text-2xl font-bold text-warning-600">
              {stats.by_severity?.high || 0}
            </div>
            <div className="text-xs text-gray-500">High Severity</div>
          </div>
        </div>
      )}

      <div className="p-4 border-t">
        <div className="flex gap-2 mb-4">
          <button
            onClick={() => setFilter('all')}
            className={`px-3 py-1 text-sm rounded-full ${
              filter === 'all'
                ? 'bg-primary-100 text-primary-700'
                : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
            }`}
          >
            All
          </button>
          <button
            onClick={() => setFilter('high')}
            className={`px-3 py-1 text-sm rounded-full ${
              filter === 'high'
                ? 'bg-danger-100 text-danger-700'
                : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
            }`}
          >
            High
          </button>
          <button
            onClick={() => setFilter('cycle')}
            className={`px-3 py-1 text-sm rounded-full ${
              filter === 'cycle'
                ? 'bg-primary-100 text-primary-700'
                : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
            }`}
          >
            Cycles
          </button>
        </div>

        <div className="space-y-2 max-h-96 overflow-y-auto">
          {filteredFlags.length === 0 ? (
            <div className="text-center py-8 text-gray-400">
              <ShieldCheck className="w-12 h-12 mx-auto mb-2 opacity-50" />
              <p>No fraud flags found</p>
            </div>
          ) : (
            filteredFlags.map((flag) => (
              <div
                key={flag.id}
                className={`p-3 rounded-lg border ${getSeverityClass(flag.severity)}`}
              >
                <div className="flex items-start gap-3">
                  {getSeverityIcon(flag.severity)}
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold capitalize">
                        {flag.flag_type.replace('_', ' ')}
                      </span>
                      <span className="text-xs opacity-75">
                        {new Date(flag.created_at).toLocaleString()}
                      </span>
                    </div>
                    <p className="text-sm mt-1 opacity-90 truncate">{flag.reason}</p>
                    <div className="flex gap-2 mt-2 text-xs">
                      {flag.user_id && (
                        <span className="px-2 py-0.5 bg-white/50 rounded">
                          User: {flag.user_id.slice(0, 8)}...
                        </span>
                      )}
                      <span className="px-2 py-0.5 bg-white/50 rounded capitalize">
                        {flag.severity}
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
