"""Reward service for managing referral rewards."""

from decimal import Decimal
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.reward import Reward
from app.models.user import User
from app.schemas.reward import RewardDistribution

logger = get_logger(__name__)
settings = get_settings()


class RewardService:
    """Service for reward calculation and distribution."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def propagate_rewards(
        self,
        new_user_id: str,
        base_reward: Optional[Decimal] = None,
    ) -> List[RewardDistribution]:
        """
        Propagate rewards up the referral chain.
        Distributes rewards to ancestors based on configured percentages.
        """
        if base_reward is None:
            base_reward = Decimal(str(settings.referral_base_reward))

        percentages = settings.referral_reward_percentages
        max_depth = settings.referral_max_depth

        distributions: List[RewardDistribution] = []

        # Get the ancestor chain
        from app.services.graph_service import GraphService

        graph_service = GraphService(self.db)
        ancestors = await graph_service.get_ancestor_chain(
            new_user_id,
            max_depth=max_depth,
        )

        # Get new user info for logging
        result = await self.db.execute(
            select(User).where(User.id == new_user_id)
        )
        new_user = result.scalar_one_or_none()
        new_username = new_user.username if new_user else "Unknown"

        # Distribute rewards
        for idx, ancestor in enumerate(ancestors):
            if idx >= len(percentages):
                break

            percentage = percentages[idx]
            reward_amount = base_reward * (Decimal(percentage) / Decimal(100))

            # Create reward record
            reward = Reward(
                user_id=ancestor["id"],
                source_user_id=new_user_id,
                amount=reward_amount,
                depth=idx + 1,
                transaction_type="referral_bonus",
            )
            self.db.add(reward)

            # Update user's reward balance
            await self._update_user_balance(ancestor["id"], reward_amount)

            distributions.append(
                RewardDistribution(
                    user_id=ancestor["id"],
                    username=ancestor["username"],
                    amount=reward_amount,
                    depth=idx + 1,
                )
            )

            logger.info(
                f"Reward distributed: {reward_amount} to {ancestor['username']} "
                f"(depth {idx + 1}, source: {new_username})"
            )

        await self.db.flush()
        return distributions

    async def _update_user_balance(
        self,
        user_id: str,
        amount: Decimal,
    ) -> None:
        """Update a user's reward balance."""
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()

        if user:
            user.reward_balance += amount
            logger.debug(
                f"Updated balance for {user.username}: {user.reward_balance}"
            )

    async def get_user_rewards(
        self,
        user_id: str,
        limit: int = 100,
        offset: int = 0,
    ) -> List[Reward]:
        """Get reward history for a user."""
        result = await self.db.execute(
            select(Reward)
            .where(Reward.user_id == user_id)
            .order_by(Reward.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_user_reward_stats(self, user_id: str) -> dict:
        """Get reward statistics for a user."""
        from sqlalchemy import func

        # Total rewards received
        total_query = select(
            func.count(Reward.id).label("count"),
            func.sum(Reward.amount).label("total"),
        ).where(Reward.user_id == user_id)

        result = await self.db.execute(total_query)
        row = result.fetchone()
        total_count = row.count if row else 0
        total_amount = row.total if row and row.total else Decimal("0.00")

        # Rewards by depth
        depth_query = select(
            Reward.depth,
            func.count(Reward.id).label("count"),
            func.sum(Reward.amount).label("total"),
        ).where(Reward.user_id == user_id).group_by(Reward.depth)

        result = await self.db.execute(depth_query)
        by_depth = {
            row.depth: {
                "count": row.count,
                "total": float(row.total) if row.total else 0,
            }
            for row in result.fetchall()
        }

        return {
            "total_rewards": total_count,
            "total_amount": float(total_amount),
            "by_depth": by_depth,
        }

    async def get_global_reward_stats(self) -> dict:
        """Get global reward statistics."""
        from sqlalchemy import func

        # Total distributed
        total_query = select(
            func.count(Reward.id).label("count"),
            func.sum(Reward.amount).label("total"),
        )

        result = await self.db.execute(total_query)
        row = result.fetchone()

        return {
            "total_rewards_distributed": float(row.total) if row and row.total else 0,
            "total_transactions": row.count if row else 0,
        }
