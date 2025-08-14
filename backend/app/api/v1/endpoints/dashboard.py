from fastapi import APIRouter, Depends
from app.api.v1.deps import get_current_active_user
from app.models.user import User
from pydantic import BaseModel

router = APIRouter()


class DashboardMetrics(BaseModel):
    total_analyses: int
    active_agents: int
    success_rate: float
    cloud_sources: int
    recent_analyses: int
    pending_analyses: int


@router.get("/metrics", response_model=DashboardMetrics)
async def get_dashboard_metrics(
    current_user: User = Depends(get_current_active_user)
):
    """Get dashboard overview metrics."""
    # Mock data for now - will be implemented with real database queries
    return DashboardMetrics(
        total_analyses=1234,
        active_agents=9,
        success_rate=92.0,
        cloud_sources=3,
        recent_analyses=45,
        pending_analyses=12
    )