"""Analytics route — backs the batch stats screen."""

from fastapi import APIRouter

from app.deps import AnalyticsServiceDep
from app.models.analytics import BatchStats

router = APIRouter(tags=["analytics"])


@router.get("/analytics", response_model=BatchStats)
async def get_analytics(service: AnalyticsServiceDep) -> BatchStats:
    """Aggregate stats across all records.

    Re-fetched by the frontend after every mutation, so it must stay cheap.
    """
    return await service.get_stats()
