"""Fraud flag schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class FraudFlagCreate(BaseModel):
    """Schema for creating a fraud flag."""

    user_id: Optional[str] = None
    referrer_id: Optional[str] = None
    flag_type: str  # cycle, self_referral, velocity, duplicate
    reason: str
    severity: str = "medium"  # low, medium, high


class FraudFlagResponse(BaseModel):
    """Schema for fraud flag response."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: Optional[str] = None
    referrer_id: Optional[str] = None
    flag_type: str
    reason: str
    severity: str
    created_at: datetime
    resolved_at: Optional[datetime] = None
    resolved_by: Optional[str] = None
