"""Dashboard schemas."""

from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel


class DashboardMetrics(BaseModel):
    """System metrics for dashboard."""

    total_users: int
    total_referrals: int
    valid_referrals: int
    rejected_referrals: int
    fraud_attempts: int
    total_rewards_distributed: Decimal
    avg_response_time_ms: float
    cycle_detection_checks: int
    active_users: int
    suspended_users: int


class ActivityEvent(BaseModel):
    """Activity event for real-time feed."""

    event_id: str
    event_type: str  # referral_claimed, reward_distributed, fraud_detected, user_registered
    user_id: Optional[str] = None
    username: Optional[str] = None
    description: str
    metadata: dict = {}
    timestamp: datetime


class ActivityFeedResponse(BaseModel):
    """Response for activity feed."""

    events: List[ActivityEvent]
    total_count: int
    has_more: bool
