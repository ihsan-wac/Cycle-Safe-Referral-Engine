"""Referral schemas."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.reward import RewardDistribution


class ReferralClaimRequest(BaseModel):
    """Schema for claiming a referral."""

    new_user_id: str = Field(..., description="ID of the new user being referred")
    referrer_code: str = Field(..., min_length=3, description="Referrer's code/username")
    claimed_at: Optional[datetime] = None


class ReferralEdgeInfo(BaseModel):
    """Information about a referral edge."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    child_id: str
    parent_id: str
    depth: int
    created_at: datetime


class ReferralClaimResponse(BaseModel):
    """Schema for referral claim response."""

    success: bool
    referral_id: Optional[str] = None
    status: str  # accepted, rejected
    reason: Optional[str] = None  # cycle_detected, self_referral, velocity, duplicate
    message: str
    flagged_as_fraud: bool = False
    rewards_distributed: List[RewardDistribution] = []
    processing_time_ms: float = 0.0


class ReferralTreeNode(BaseModel):
    """Node in the referral tree structure."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    username: str
    email: str
    reward_balance: float
    status: str
    depth: int
    children: List["ReferralTreeNode"] = []


# Resolve forward reference
ReferralTreeNode.model_rebuild()
