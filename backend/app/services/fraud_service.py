"""Fraud detection service."""

import time
from datetime import datetime, timedelta
from typing import Optional, Tuple

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.logging import get_logger
from app.db.redis import RateLimiter
from app.models.fraud_flag import FraudFlag
from app.models.user import User

logger = get_logger(__name__)
settings = get_settings()


class FraudService:
    """Service for fraud detection and flagging."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.rate_limiter = RateLimiter(
            limit=settings.referral_velocity_limit,
            window_seconds=3600,  # 1 hour
        )

    async def check_self_referral(
        self,
        new_user_id: str,
        referrer_id: str,
    ) -> Tuple[bool, Optional[str]]:
        """
        Check if user is trying to refer themselves.
        Returns (is_fraud, reason).
        """
        if new_user_id == referrer_id:
            return True, "User attempted to refer themselves"
        return False, None

    async def check_duplicate_referral(
        self,
        new_user_id: str,
    ) -> Tuple[bool, Optional[str]]:
        """
        Check if user already has a referrer.
        Returns (is_fraud, reason).
        """
        result = await self.db.execute(
            select(User.referrer_id).where(User.id == new_user_id)
        )
        existing_referrer = result.scalar_one_or_none()

        if existing_referrer:
            return True, f"User already has a referrer (ID: {existing_referrer})"
        return False, None

    async def check_velocity_limit(
        self,
        referrer_id: str,
    ) -> Tuple[bool, Optional[str], int]:
        """
        Check if referrer has exceeded velocity limit.
        Returns (is_fraud, reason, current_count).
        """
        # Use current hour bucket
        hour_bucket = datetime.utcnow().strftime("%Y%m%d%H")
        key = f"referral_velocity:{referrer_id}:{hour_bucket}"

        is_allowed, count = await self.rate_limiter.is_allowed(key)

        if not is_allowed:
            return (
                True,
                f"Exceeded velocity limit: {count} referrals/hour "
                f"(limit: {settings.referral_velocity_limit})",
                count,
            )
        return False, None, count

    async def create_fraud_flag(
        self,
        user_id: Optional[str],
        referrer_id: Optional[str],
        flag_type: str,
        reason: str,
        severity: str = "medium",
    ) -> FraudFlag:
        """Create a fraud flag record."""
        fraud_flag = FraudFlag(
            user_id=user_id,
            referrer_id=referrer_id,
            flag_type=flag_type,
            reason=reason,
            severity=severity,
        )
        self.db.add(fraud_flag)
        await self.db.flush()
        await self.db.refresh(fraud_flag)

        logger.warning(
            f"Fraud flagged: type={flag_type}, user={user_id}, "
            f"referrer={referrer_id}, reason={reason}"
        )

        return fraud_flag

    async def get_fraud_flags(
        self,
        flag_type: Optional[str] = None,
        severity: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[list[FraudFlag], int]:
        """Get fraud flags with optional filtering."""
        query = select(FraudFlag)

        if flag_type:
            query = query.where(FraudFlag.flag_type == flag_type)
        if severity:
            query = query.where(FraudFlag.severity == severity)

        # Get total count
        count_query = select(func.count(FraudFlag.id))
        if flag_type:
            count_query = count_query.where(FraudFlag.flag_type == flag_type)
        if severity:
            count_query = count_query.where(FraudFlag.severity == severity)

        total_result = await self.db.execute(count_query)
        total = total_result.scalar_one()

        # Get paginated results
        query = query.order_by(FraudFlag.created_at.desc())
        query = query.offset(offset).limit(limit)

        result = await self.db.execute(query)
        flags = result.scalars().all()

        return list(flags), total

    async def get_fraud_stats(self) -> dict:
        """Get fraud statistics."""
        # Total flags by type
        type_query = select(
            FraudFlag.flag_type,
            func.count(FraudFlag.id).label("count"),
        ).group_by(FraudFlag.flag_type)

        result = await self.db.execute(type_query)
        by_type = {row.flag_type: row.count for row in result.fetchall()}

        # Total flags by severity
        severity_query = select(
            FraudFlag.severity,
            func.count(FraudFlag.id).label("count"),
        ).group_by(FraudFlag.severity)

        result = await self.db.execute(severity_query)
        by_severity = {row.severity: row.count for row in result.fetchall()}

        # Recent flags (last 24 hours)
        day_ago = datetime.utcnow() - timedelta(days=1)
        recent_query = select(func.count(FraudFlag.id)).where(
            FraudFlag.created_at >= day_ago
        )

        result = await self.db.execute(recent_query)
        recent_count = result.scalar_one()

        return {
            "total_flags": sum(by_type.values()),
            "by_type": by_type,
            "by_severity": by_severity,
            "recent_24h": recent_count,
        }

    async def run_all_checks(
        self,
        new_user_id: str,
        referrer_id: str,
    ) -> Tuple[bool, list[dict]]:
        """
        Run all fraud detection checks.
        Returns (is_fraud, list of violations).
        """
        violations = []

        # Check 1: Self-referral
        is_fraud, reason = await self.check_self_referral(new_user_id, referrer_id)
        if is_fraud:
            violations.append({
                "type": "self_referral",
                "reason": reason,
                "severity": "high",
            })

        # Check 2: Duplicate referral
        is_fraud, reason = await self.check_duplicate_referral(new_user_id)
        if is_fraud:
            violations.append({
                "type": "duplicate",
                "reason": reason,
                "severity": "medium",
            })

        # Check 3: Velocity limit
        is_fraud, reason, count = await self.check_velocity_limit(referrer_id)
        if is_fraud:
            violations.append({
                "type": "velocity",
                "reason": reason,
                "severity": "medium",
                "count": count,
            })

        return len(violations) > 0, violations
