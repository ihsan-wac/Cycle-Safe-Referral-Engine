"""Dashboard API endpoints."""

from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.dashboard import ActivityEvent, DashboardMetrics
from app.services.referral_service import ReferralService

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get(
    "/metrics",
    response_model=DashboardMetrics,
    summary="Get dashboard metrics",
    description="""
    Get key system metrics for the dashboard:
    - Total users, active/suspended counts
    - Total referrals (valid vs rejected)
    - Fraud attempts by type
    - Total rewards distributed
    - Average response times
    """,
)
async def get_dashboard_metrics(
    db: AsyncSession = Depends(get_db),
) -> DashboardMetrics:
    """Get system-wide metrics for the dashboard."""
    service = ReferralService(db)
    stats = await service.get_system_stats()

    # Calculate valid vs rejected
    total_referrals = stats.get("total_referrals", 0)
    fraud_attempts = stats.get("fraud_attempts", 0)
    # Assume fraud attempts were rejected, rest are valid
    valid_referrals = max(0, total_referrals - fraud_attempts)
    rejected_referrals = fraud_attempts  # Simplification

    return DashboardMetrics(
        total_users=stats.get("total_users", 0),
        total_referrals=total_referrals,
        valid_referrals=valid_referrals,
        rejected_referrals=rejected_referrals,
        fraud_attempts=fraud_attempts,
        total_rewards_distributed=stats.get("total_rewards_distributed", 0),
        avg_response_time_ms=45.0,  # Placeholder - would track in production
        cycle_detection_checks=total_referrals,
        active_users=stats.get("active_users", 0),
        suspended_users=stats.get("suspended_users", 0),
    )


@router.get(
    "/activity",
    response_model=dict,
    summary="Get activity feed",
    description="Get recent system activity for the dashboard feed.",
)
async def get_activity_feed(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get recent activity feed."""
    # This is a simplified implementation
    # In production, you'd have an activity/audit log table

    from sqlalchemy import select

    from app.models.fraud_flag import FraudFlag
    from app.models.reward import Reward
    from app.models.user import User

    events = []

    # Get recent users
    result = await db.execute(
        select(User)
        .order_by(User.created_at.desc())
        .limit(limit)
    )
    users = result.scalars().all()

    for user in users:
        events.append(
            ActivityEvent(
                event_id=f"user_{user.id}",
                event_type="user_registered",
                user_id=str(user.id),
                username=user.username,
                description=f"New user registered: {user.username}",
                metadata={"email": user.email},
                timestamp=user.created_at,
            )
        )

    # Get recent rewards
    result = await db.execute(
        select(Reward, User)
        .join(User, Reward.user_id == User.id)
        .order_by(Reward.created_at.desc())
        .limit(limit)
    )
    rewards = result.all()

    for reward, user in rewards:
        events.append(
            ActivityEvent(
                event_id=f"reward_{reward.id}",
                event_type="reward_distributed",
                user_id=str(reward.user_id),
                username=user.username,
                description=f"Reward distributed: ${float(reward.amount):.2f} to {user.username}",
                metadata={
                    "amount": float(reward.amount),
                    "depth": reward.depth,
                    "source_user_id": reward.source_user_id,
                },
                timestamp=reward.created_at,
            )
        )

    # Get recent fraud flags
    result = await db.execute(
        select(FraudFlag)
        .order_by(FraudFlag.created_at.desc())
        .limit(limit)
    )
    flags = result.scalars().all()

    for flag in flags:
        events.append(
            ActivityEvent(
                event_id=f"fraud_{flag.id}",
                event_type="fraud_detected",
                user_id=flag.user_id,
                description=f"Fraud detected: {flag.flag_type}",
                metadata={
                    "flag_type": flag.flag_type,
                    "severity": flag.severity,
                    "reason": flag.reason,
                },
                timestamp=flag.created_at,
            )
        )

    # Sort by timestamp descending
    events.sort(key=lambda x: x.timestamp, reverse=True)
    events = events[:limit]

    return {
        "events": events,
        "total_count": len(events),
        "has_more": len(events) >= limit,
    }
