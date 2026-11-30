from uuid import uuid4

from app.domain.models.audit import GENESIS_HASH, AuditEvent, compute_audit_hash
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

    def verify(self) -> dict[str, object]:
        events = sorted(
            self._repository.list(),
            key=lambda event: (event.created_at, event.id),
        )
        previous_hash = GENESIS_HASH
        first_invalid_event_id: str | None = None
        for event in events:
            expected_hash = compute_audit_hash(event)
            if first_invalid_event_id is None and (
                event.previous_hash != previous_hash or event.event_hash != expected_hash
            ):
                first_invalid_event_id = event.id
            previous_hash = event.event_hash
        return {
            "valid": first_invalid_event_id is None,
            "events_checked": len(events),
            "first_invalid_event_id": first_invalid_event_id,
        }
