"""User API endpoints."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from app.db.session import get_db
from app.schemas.reward import RewardResponse
from app.schemas.user import UserCreate, UserGraphResponse, UserResponse
from app.services.referral_service import ReferralService
from app.services.reward_service import RewardService

router = APIRouter(prefix="/user", tags=["user"])


@router.post(
    "",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new user",
)
async def create_user(
    request: UserCreate,
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    """Create a new user (without referral)."""
    from sqlalchemy import select

    from app.models.user import User

    # Check for existing email or username
    result = await db.execute(
        select(User).where(
            (User.email == request.email) | (User.username == request.username)
        )
    )
    existing = result.scalar_one_or_none()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this email or username already exists",
        )

    user = User(
        email=request.email,
        username=request.username,
        referrer_id=request.referrer_id,
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)

    return UserResponse.model_validate(user)


@router.get(
    "/search",
    response_model=List[UserResponse],
    summary="Search users by username or email",
)
async def search_users(
    q: str = Query(..., min_length=1, description="Search query"),
    limit: int = Query(default=10, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
) -> List[UserResponse]:
    """Search users by username or email (partial match)."""
    from sqlalchemy import select, or_
    from app.models.user import User

    search_pattern = f"%{q}%"
    result = await db.execute(
        select(User)
        .where(
            or_(
                User.username.ilike(search_pattern),
                User.email.ilike(search_pattern),
            )
        )
        .limit(limit)
    )
    users = result.scalars().all()
    return [UserResponse.model_validate(u) for u in users]


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    summary="Get user by ID",
)
async def get_user(
    user_id: str,
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    """Get user details by ID."""
    from sqlalchemy import select

    from app.models.user import User

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return UserResponse.model_validate(user)


@router.get(
    "/{user_id}/graph",
    response_model=dict,
    summary="Get user's referral graph",
    description="""
    Get the complete referral graph for a user including:
    - User details
    - Ancestor chain (who referred them, up the chain)
    - Descendant tree (who they referred, down the tree)
    - Statistics
    """,
)
async def get_user_graph(
    user_id: str,
    max_depth: int = Query(default=5, ge=1, le=10),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get user's referral graph with ancestors and descendants."""
    service = ReferralService(db)

    try:
        graph = await service.get_user_graph(user_id, max_depth=max_depth)
        return graph
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


@router.get(
    "/{user_id}/rewards",
    response_model=List[RewardResponse],
    summary="Get user's reward history",
)
async def get_user_rewards(
    user_id: str,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> List[RewardResponse]:
    """Get reward history for a user."""
    service = RewardService(db)
    rewards = await service.get_user_rewards(user_id, limit=limit, offset=offset)
    return [RewardResponse.model_validate(r) for r in rewards]


@router.get(
    "/{user_id}/reward-stats",
    response_model=dict,
    summary="Get user's reward statistics",
)
async def get_user_reward_stats(
    user_id: str,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get reward statistics for a user."""
    service = RewardService(db)
    stats = await service.get_user_reward_stats(user_id)
    return stats
