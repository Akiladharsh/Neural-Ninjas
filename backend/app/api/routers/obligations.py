from fastapi import APIRouter

from app.api.schemas.responses import ObligationResponse
from app.infrastructure.persistence.repositories import SqlObligationRepository

router = APIRouter(tags=["obligations"])


@router.get("/obligations", response_model=list[ObligationResponse])
def list_obligations() -> list[ObligationResponse]:
    return [
        ObligationResponse.model_validate(item.model_dump())
        for item in SqlObligationRepository().list()
    ]
