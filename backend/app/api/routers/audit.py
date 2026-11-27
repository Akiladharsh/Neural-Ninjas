from fastapi import APIRouter

from app.api.schemas.responses import AuditEventResponse
from app.application.audit_service import AuditService
from app.infrastructure.persistence.repositories import SqlAuditRepository

router = APIRouter(tags=["audit"])


@router.get("/audit", response_model=list[AuditEventResponse])
def list_audit_events(entity_id: str | None = None) -> list[AuditEventResponse]:
    service = AuditService(SqlAuditRepository())
    return [
        AuditEventResponse.model_validate(event.model_dump()) for event in service.list(entity_id)
    ]
