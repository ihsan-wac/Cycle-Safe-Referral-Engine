export interface DashboardMetrics {
  total_users: number;
  total_referrals: number;
  valid_referrals: number;
  rejected_referrals: number;
  fraud_attempts: number;
  total_rewards_distributed: number;
  avg_response_time_ms: number;
  cycle_detection_checks: number;
  active_users: number;
  suspended_users: number;
}

export interface ActivityEvent {
  event_id: string;
  event_type: 'user_registered' | 'referral_claimed' | 'reward_distributed' | 'fraud_detected';
  user_id?: string;
  username?: string;
  description: string;
  metadata: Record<string, unknown>;
  timestamp: string;
}

export interface FraudFlag {
  id: string;
  user_id?: string;
  referrer_id?: string;
  flag_type: 'cycle' | 'self_referral' | 'velocity' | 'duplicate';
  reason: string;
  severity: 'low' | 'medium' | 'high';
  created_at: string;
}

export interface UserNode {
  id: string;
  username: string;
  email: string;
  reward_balance: number;
  status: string;
  depth: number;
  children?: UserNode[];
}

export interface UserGraph {
  user: {
    id: string;
    username: string;
    email: string;
    reward_balance: number;
    status: string;
  };
  ancestors: UserNode[];
  descendants: UserNode[];
  total_descendants: number;
  max_depth: number;
}

export interface ReferralClaimResult {
  success: boolean;
  status: 'accepted' | 'rejected';
  reason?: string;
  message: string;
  flagged_as_fraud: boolean;
  rewards_distributed: Array<{
    user_id: string;
    username: string;
    amount: number;
    depth: number;
  }>;
  processing_time_ms: number;
}
