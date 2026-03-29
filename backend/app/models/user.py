"""User model."""

from decimal import Decimal
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.fraud_flag import FraudFlag
    from app.models.referral import ReferralEdge
    from app.models.reward import Reward


class User(Base):
    """User model representing a node in the referral graph."""

    __tablename__ = "users"

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
    )
    username: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        index=True,
        nullable=False,
    )
    referrer_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    reward_balance: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        default=Decimal("0.00"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(20),
        default="active",
        nullable=False,
    )  # active, suspended, flagged

    # Relationships
    referrer: Mapped[Optional["User"]] = relationship(
        "User",
        remote_side="User.id",
        back_populates="referrals",
    )
    referrals: Mapped[List["User"]] = relationship(
        "User",
        back_populates="referrer",
    )
    referral_edges_as_child: Mapped[List["ReferralEdge"]] = relationship(
        "ReferralEdge",
        foreign_keys="ReferralEdge.child_id",
        back_populates="child",
    )
    referral_edges_as_parent: Mapped[List["ReferralEdge"]] = relationship(
        "ReferralEdge",
        foreign_keys="ReferralEdge.parent_id",
        back_populates="parent",
    )
    rewards: Mapped[List["Reward"]] = relationship(
        "Reward",
        back_populates="user",
        foreign_keys="Reward.user_id",
    )
    fraud_flags: Mapped[List["FraudFlag"]] = relationship(
        "FraudFlag",
        back_populates="user",
        foreign_keys="FraudFlag.user_id",
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, username={self.username}, status={self.status})>"
