"""User schemas."""

from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserBase(BaseModel):
    """Base user schema."""

    email: EmailStr
    username: str = Field(..., min_length=3, max_length=100)


class UserCreate(UserBase):
    """Schema for creating a new user."""

    referrer_id: Optional[str] = None


class UserResponse(UserBase):
    """Schema for user response."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    referrer_id: Optional[str] = None
    reward_balance: Decimal = Decimal("0.00")
    status: str = "active"
    created_at: datetime
    updated_at: datetime


class ReferralTreeNode(BaseModel):
    """Node in the referral tree."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    username: str
    email: str
    reward_balance: Decimal
    status: str
    depth: int
    children: List["ReferralTreeNode"] = []


class UserGraphResponse(BaseModel):
    """Schema for user graph response."""

    user: UserResponse
    ancestors: List[UserResponse] = []  # Upward chain
    descendants: List[ReferralTreeNode] = []  # Downward tree
    total_descendants: int = 0
    max_depth: int = 0


# Resolve forward reference
ReferralTreeNode.model_rebuild()
