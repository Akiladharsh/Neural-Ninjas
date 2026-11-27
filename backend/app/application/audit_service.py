from uuid import uuid4

from app.domain.models.audit import AuditEvent
from app.domain.ports.repositories import AuditRepository


class AuditService:
    def __init__(self, repository: AuditRepository) -> None:
        self._repository = repository

    def record(
        self,
        *,
        entity_id: str,
        actor: str,
        action: str,
        comment: str | None = None,
        before_payload: dict[str, object] | None = None,
        after_payload: dict[str, object] | None = None,
    ) -> AuditEvent:
        event = AuditEvent(
            id=str(uuid4()),
            entity_id=entity_id,
            actor=actor,
            action=action,
            comment=comment,
            before_payload=before_payload,
            after_payload=after_payload,
        )
        self._repository.append(event)
        return event

    def list(self, entity_id: str | None = None) -> list[AuditEvent]:
        return self._repository.list(entity_id)
