"""Reward schemas."""

from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class RewardCreate(BaseModel):
    """Schema for creating a reward."""

    user_id: str
    source_user_id: Optional[str] = None
    amount: Decimal = Field(..., gt=0)
    depth: int = Field(..., ge=1)
    transaction_type: str = "referral_bonus"


class RewardResponse(BaseModel):
    """Schema for reward response."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    source_user_id: Optional[str] = None
    amount: Decimal
    depth: int
    transaction_type: str
    created_at: datetime


class RewardDistribution(BaseModel):
    """Schema for reward distribution info."""

    user_id: str
    username: str
    amount: Decimal
    depth: int
