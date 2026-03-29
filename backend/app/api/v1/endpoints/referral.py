"""Referral API endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from app.db.session import get_db
from app.schemas.referral import ReferralClaimRequest, ReferralClaimResponse
from app.services.referral_service import ReferralService

router = APIRouter(prefix="/referral", tags=["referral"])


@router.post(
    "/claim",
    response_model=ReferralClaimResponse,
    status_code=status.HTTP_200_OK,
    summary="Claim a referral",
    description="""
    Process a referral claim with full fraud detection and cycle prevention.
    
    This endpoint:
    - Validates the referrer exists
    - Runs fraud checks (self-referral, velocity, duplicate)
    - Performs real-time cycle detection using DAG verification
    - Creates the referral relationship if valid
    - Distributes rewards up the chain
    
    Response time target: <100ms for cycle detection
    """,
)
async def claim_referral(
    request: ReferralClaimRequest,
    db: AsyncSession = Depends(get_db),
) -> ReferralClaimResponse:
    """Claim a referral with cycle-safe DAG enforcement."""
    service = ReferralService(db)

    try:
        result = await service.claim_referral(
            new_user_id=request.new_user_id,
            referrer_code=request.referrer_code,
        )
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process referral: {str(e)}",
        )
