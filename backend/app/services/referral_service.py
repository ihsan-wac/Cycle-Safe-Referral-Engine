"""Referral service - main business logic orchestrator."""

import time
from decimal import Decimal
from typing import List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.referral import ReferralEdge
from app.models.user import User
from app.schemas.referral import ReferralClaimResponse, ReferralTreeNode
from app.schemas.reward import RewardDistribution
from app.services.fraud_service import FraudService
from app.services.graph_service import GraphService
from app.services.reward_service import RewardService

logger = get_logger(__name__)
settings = get_settings()


class ReferralService:
    """Main service for referral operations."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.graph_service = GraphService(db)
        self.fraud_service = FraudService(db)
        self.reward_service = RewardService(db)

    async def claim_referral(
        self,
        new_user_id: str,
        referrer_code: str,
    ) -> ReferralClaimResponse:
        """
        Process a referral claim.
        This is the main entry point for the referral system.
        """
        start_time = time.time()

        # Find referrer by username/code
        referrer = await self._get_user_by_username(referrer_code)
        if not referrer:
            processing_time = (time.time() - start_time) * 1000
            return ReferralClaimResponse(
                success=False,
                status="rejected",
                reason="referrer_not_found",
                message=f"Referrer with code '{referrer_code}' not found",
                flagged_as_fraud=False,
                processing_time_ms=processing_time,
            )

        referrer_id = str(referrer.id)

        # Step 1: Run fraud checks
        is_fraud, violations = await self.fraud_service.run_all_checks(
            new_user_id, referrer_id
        )

        if is_fraud:
            # Flag all violations
            for violation in violations:
                await self.fraud_service.create_fraud_flag(
                    user_id=new_user_id,
                    referrer_id=referrer_id,
                    flag_type=violation["type"],
                    reason=violation["reason"],
                    severity=violation["severity"],
                )

            processing_time = (time.time() - start_time) * 1000
            return ReferralClaimResponse(
                success=False,
                status="rejected",
                reason=violations[0]["type"],
                message=violations[0]["reason"],
                flagged_as_fraud=True,
                processing_time_ms=processing_time,
            )

        # Step 2: Check for cycles (critical DAG enforcement)
        would_cycle, cycle_check_time = await self.graph_service.would_create_cycle(
            new_user_id, referrer_id
        )

        if would_cycle:
            # Flag as fraud
            await self.fraud_service.create_fraud_flag(
                user_id=new_user_id,
                referrer_id=referrer_id,
                flag_type="cycle",
                reason=f"Referral would create a cycle in the DAG: {new_user_id} -> {referrer_id}",
                severity="high",
            )

            processing_time = (time.time() - start_time) * 1000
            return ReferralClaimResponse(
                success=False,
                status="rejected",
                reason="cycle_detected",
                message="This referral would create a cycle and has been rejected to maintain DAG integrity",
                flagged_as_fraud=True,
                processing_time_ms=processing_time,
            )

        # Step 3: Create the referral relationship
        try:
            await self._create_referral(new_user_id, referrer_id)
        except Exception as e:
            logger.error(f"Failed to create referral: {e}")
            processing_time = (time.time() - start_time) * 1000
            return ReferralClaimResponse(
                success=False,
                status="rejected",
                reason="internal_error",
                message="Failed to process referral. Please try again.",
                flagged_as_fraud=False,
                processing_time_ms=processing_time,
            )

        # Step 4: Build referral edges for efficient graph traversal
        await self.graph_service.build_referral_edges(new_user_id, referrer_id)

        # Step 5: Distribute rewards
        rewards = await self.reward_service.propagate_rewards(new_user_id)

        processing_time = (time.time() - start_time) * 1000

        logger.info(
            f"Referral accepted: {new_user_id} -> {referrer_code} "
            f"(time: {processing_time:.2f}ms, rewards: {len(rewards)})"
        )

        return ReferralClaimResponse(
            success=True,
            referral_id=new_user_id,  # Using user_id as referral_id for simplicity
            status="accepted",
            message="Referral accepted successfully",
            flagged_as_fraud=False,
            rewards_distributed=rewards,
            processing_time_ms=processing_time,
        )

    async def _get_user_by_username(self, username: str) -> Optional[User]:
        """Get user by username (used as referral code)."""
        result = await self.db.execute(
            select(User).where(User.username == username)
        )
        return result.scalar_one_or_none()

    async def _create_referral(
        self,
        new_user_id: str,
        referrer_id: str,
    ) -> None:
        """Create the referral relationship."""
        result = await self.db.execute(
            select(User).where(User.id == new_user_id)
        )
        user = result.scalar_one_or_none()

        if not user:
            raise ValueError(f"User {new_user_id} not found")

        user.referrer_id = referrer_id
        await self.db.flush()

    async def get_user_graph(
        self,
        user_id: str,
        max_depth: int = 5,
    ) -> dict:
        """Get complete graph information for a user."""
        # Get user details
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()

        if not user:
            raise ValueError(f"User {user_id} not found")

        # Get ancestors (upward chain)
        ancestors = await self.graph_service.get_ancestor_chain(user_id, max_depth=10)

        # Get descendants (downward tree)
        descendants = await self.graph_service.get_descendant_tree(user_id, max_depth)

        # Get stats
        stats = await self.graph_service.get_referral_stats(user_id)

        return {
            "user": {
                "id": str(user.id),
                "username": user.username,
                "email": user.email,
                "reward_balance": float(user.reward_balance),
                "status": user.status,
                "created_at": user.created_at.isoformat(),
                "updated_at": user.updated_at.isoformat(),
            },
            "ancestors": ancestors,
            "descendants": descendants,
            "total_descendants": stats["total_referrals"],
            "max_depth": stats["max_depth"],
        }

    async def get_system_stats(self) -> dict:
        """Get overall system statistics."""
        from sqlalchemy import func

        # User stats
        user_stats = await self.db.execute(
            select(
                func.count(User.id).label("total"),
                func.count(User.id)
                .filter(User.status == "active")
                .label("active"),
                func.count(User.id)
                .filter(User.status == "suspended")
                .label("suspended"),
            )
        )
        user_row = user_stats.fetchone()

        # Referral stats (users with referrer)
        referral_stats = await self.db.execute(
            select(func.count(User.id)).where(User.referrer_id.isnot(None))
        )
        total_referrals = referral_stats.scalar_one()

        # Total reward distributed
        reward_stats = await self.reward_service.get_global_reward_stats()

        # Fraud stats
        fraud_stats = await self.fraud_service.get_fraud_stats()

        return {
            "total_users": user_row.total if user_row else 0,
            "active_users": user_row.active if user_row else 0,
            "suspended_users": user_row.suspended if user_row else 0,
            "total_referrals": total_referrals,
            "total_rewards_distributed": reward_stats["total_rewards_distributed"],
            "fraud_attempts": fraud_stats["total_flags"],
            "fraud_by_type": fraud_stats["by_type"],
        }

    def _build_tree_nodes(
        self,
        nodes_data: List[dict],
        parent_id: Optional[str] = None,
    ) -> List[ReferralTreeNode]:
        """Build tree structure from flat list."""
        # This is a helper method if needed
        # Currently using the SQL-based tree building in graph_service
        return []
