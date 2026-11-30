from fastapi import APIRouter
from pydantic import BaseModel

from app.core.config import get_settings
from app.infrastructure.persistence.repositories import (
    SqlDocumentRepository,
    SqlFindingRepository,
    SqlObligationRepository,
)

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: str
    mode: str
    counts: dict[str, int]


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        mode="offline" if settings.llm_provider == "offline" else "llm",
        counts={
            "documents": len(SqlDocumentRepository().list()),
            "obligations": len(SqlObligationRepository().list()),
            "findings": len(SqlFindingRepository().list()),
        },
    )
