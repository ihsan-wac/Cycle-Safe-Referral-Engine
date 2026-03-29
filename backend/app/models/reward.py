"""Reward model for tracking referral rewards."""

from decimal import Decimal
from typing import TYPE_CHECKING, Optional

from sqlalchemy import ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.user import User


class Reward(Base):
    """Tracks reward transactions in the referral system."""

    __tablename__ = "rewards"

    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_user_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )  # The user whose referral triggered this reward
    amount: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
    )
    depth: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )  # How many levels up from source_user
    transaction_type: Mapped[str] = mapped_column(
        String(50),
        default="referral_bonus",
        nullable=False,
    )  # referral_bonus, adjustment, etc.

    # Relationships
    user: Mapped["User"] = relationship(
        "User",
        foreign_keys=[user_id],
        back_populates="rewards",
    )
    source_user: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[source_user_id],
    )

    def __repr__(self) -> str:
        return f"<Reward(user={self.user_id}, amount={self.amount}, depth={self.depth})>"
