"""Referral edge model for explicit graph structure."""

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.user import User


class ReferralEdge(Base):
    """
    Represents a directed edge in the referral graph.
    Each edge tracks the relationship from child to parent at a specific depth.
    """

    __tablename__ = "referral_edges"

    child_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    parent_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    depth: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
    )  # Distance from child to parent (1 = direct referrer)

    # Relationships
    child: Mapped["User"] = relationship(
        "User",
        foreign_keys=[child_id],
        back_populates="referral_edges_as_child",
    )
    parent: Mapped["User"] = relationship(
        "User",
        foreign_keys=[parent_id],
        back_populates="referral_edges_as_parent",
    )

    # Ensure unique edges
    __table_args__ = (
        UniqueConstraint("child_id", "parent_id", name="unique_referral_edge"),
    )

    def __repr__(self) -> str:
        return f"<ReferralEdge(child={self.child_id}, parent={self.parent_id}, depth={self.depth})>"
