import { useEffect, useState } from 'react';
import { AlertTriangle, DollarSign, RefreshCw, UserPlus } from 'lucide-react';
import { dashboardApi } from '../api/client';
import type { ActivityEvent } from '../types';

export function ActivityFeed() {
  const [events, setEvents] = useState<ActivityEvent[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadActivity();
    const interval = setInterval(loadActivity, 10000); // Poll every 10s
    return () => clearInterval(interval);
  }, []);

  const loadActivity = async () => {
    try {
      const response = await dashboardApi.getActivity(20);
      setEvents(response.data.events);
    } catch (err) {
      console.error('Failed to load activity:', err);
    } finally {
      setLoading(false);
    }
  };

  const getEventIcon = (eventType: string) => {
    switch (eventType) {
      case 'user_registered':
        return <UserPlus className="w-5 h-5 text-primary-500" />;
      case 'reward_distributed':
        return <DollarSign className="w-5 h-5 text-success-500" />;
      case 'fraud_detected':
        return <AlertTriangle className="w-5 h-5 text-danger-500" />;
      default:
        return <RefreshCw className="w-5 h-5 text-gray-500" />;
    }
  };

  const getEventColor = (eventType: string) => {
    switch (eventType) {
      case 'user_registered':
        return 'bg-primary-50 border-primary-200';
      case 'reward_distributed':
        return 'bg-success-50 border-success-200';
      case 'fraud_detected':
        return 'bg-danger-50 border-danger-200';
      default:
        return 'bg-gray-50 border-gray-200';
    }
  };

  if (loading) {
    return (
      <div className="bg-white rounded-lg shadow p-6 animate-pulse">
        <div className="h-6 bg-gray-200 rounded w-1/3 mb-4" />
        <div className="space-y-3">
          {[...Array(5)].map((_, i) => (
            <div key={i} className="h-14 bg-gray-100 rounded" />
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-lg shadow">
      <div className="p-4 border-b">
        <h2 className="text-lg font-semibold text-gray-800">Activity Feed</h2>
        <p className="text-sm text-gray-500">Real-time system events</p>
      </div>

      <div className="p-4">
        <div className="space-y-3 max-h-96 overflow-y-auto">
          {events.length === 0 ? (
            <div className="text-center py-8 text-gray-400">
              <RefreshCw className="w-12 h-12 mx-auto mb-2 opacity-50" />
              <p>No recent activity</p>
            </div>
          ) : (
            events.map((event) => (
              <div
                key={event.event_id}
                className={`p-3 rounded-lg border ${getEventColor(event.event_type)}`}
              >
                <div className="flex items-start gap-3">
                  <div className="mt-0.5">{getEventIcon(event.event_type)}</div>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-gray-800">
                      {event.description}
                    </p>
                    <div className="flex items-center gap-2 mt-1">
                      <span className="text-xs text-gray-500">
                        {new Date(event.timestamp).toLocaleString()}
                      </span>
                      {event.username && (
                        <span className="text-xs px-2 py-0.5 bg-white/70 rounded-full">
                          @{event.username}
                        </span>
                      )}
                    </div>
                    {event.metadata && Object.keys(event.metadata).length > 0 && (
                      <div className="mt-2 text-xs text-gray-600">
                        {event.metadata.amount && (
                          <span className="font-semibold">
                            Amount: ${event.metadata.amount}
                          </span>
                        )}
                        {event.metadata.flag_type && (
                          <span className="capitalize">
                            Type: {event.metadata.flag_type}
                          </span>
                        )}
                      </div>
                    )}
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
