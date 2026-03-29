"""Fraud flag model for tracking suspicious activities."""

from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.user import User


class FraudFlag(Base):
    """Records potential fraud attempts in the referral system."""

    __tablename__ = "fraud_flags"

    user_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    referrer_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    flag_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
    )  # cycle, self_referral, velocity, duplicate
    reason: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    severity: Mapped[str] = mapped_column(
        String(20),
        default="medium",
        nullable=False,
    )  # low, medium, high
    resolved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    resolved_by: Mapped[Optional[str]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Relationships
    user: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[user_id],
        back_populates="fraud_flags",
    )
    referrer: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[referrer_id],
    )
    resolver: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[resolved_by],
    )

    def __repr__(self) -> str:
        return f"<FraudFlag(type={self.flag_type}, severity={self.severity})>"
