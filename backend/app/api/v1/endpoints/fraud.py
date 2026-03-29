"""Fraud detection API endpoints."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from app.db.session import get_db
from app.schemas.fraud import FraudFlagResponse
from app.services.fraud_service import FraudService

router = APIRouter(prefix="/fraud", tags=["fraud"])


@router.get(
    "/flags",
    response_model=dict,
    summary="Get fraud flags",
    description="List fraud flags with optional filtering by type and severity.",
)
async def get_fraud_flags(
    flag_type: Optional[str] = Query(None, description="Filter by flag type"),
    severity: Optional[str] = Query(None, description="Filter by severity"),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get fraud flags with filtering."""
    service = FraudService(db)
    flags, total = await service.get_fraud_flags(
        flag_type=flag_type,
        severity=severity,
        limit=limit,
        offset=offset,
    )

    return {
        "flags": [FraudFlagResponse.model_validate(f) for f in flags],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get(
    "/stats",
    response_model=dict,
    summary="Get fraud statistics",
)
async def get_fraud_stats(
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get fraud detection statistics."""
    service = FraudService(db)
    stats = await service.get_fraud_stats()
    return stats
