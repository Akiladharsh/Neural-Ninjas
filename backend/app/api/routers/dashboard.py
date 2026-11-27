from fastapi import APIRouter

from app.api.schemas.responses import DashboardResponse
from app.core.container import create_dashboard_service

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard/summary", response_model=DashboardResponse)
def dashboard_summary() -> DashboardResponse:
    return DashboardResponse.model_validate(create_dashboard_service().summary())
