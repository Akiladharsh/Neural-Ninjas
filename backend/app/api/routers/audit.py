from fastapi import APIRouter
from pydantic import BaseModel

from app.api.schemas.responses import AuditEventResponse
from app.application.audit_service import AuditService
from app.infrastructure.persistence.repositories import SqlAuditRepository

router = APIRouter(tags=["audit"])


class AuditVerificationResponse(BaseModel):
    valid: bool
    events_checked: int
    first_invalid_event_id: str | None


@router.get("/audit", response_model=list[AuditEventResponse])
def list_audit_events(entity_id: str | None = None) -> list[AuditEventResponse]:
    service = AuditService(SqlAuditRepository())
    return [
        AuditEventResponse.model_validate(event.model_dump()) for event in service.list(entity_id)
    ]


@router.get("/audit/verify", response_model=AuditVerificationResponse)
def verify_audit_chain() -> AuditVerificationResponse:
    return AuditVerificationResponse(**AuditService(SqlAuditRepository()).verify())
