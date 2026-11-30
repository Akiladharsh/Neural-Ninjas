from datetime import timedelta

from sqlmodel import Session, SQLModel, create_engine

from app.application.audit_service import AuditService
from app.domain.models.audit import GENESIS_HASH, AuditEvent, compute_audit_hash
from app.infrastructure.persistence import repositories
from app.infrastructure.persistence.repositories import SqlAuditRepository
from app.infrastructure.persistence.tables import AuditEventTable


class InMemoryAuditRepository:
    def __init__(self) -> None:
        self.events: list[AuditEvent] = []

    def append(self, event: AuditEvent) -> None:
        if self.events:
            latest = self.events[-1]
            event.previous_hash = latest.event_hash
            if event.created_at <= latest.created_at:
                event.created_at = latest.created_at + timedelta(microseconds=1)
        else:
            event.previous_hash = GENESIS_HASH
        event.event_hash = compute_audit_hash(event)
        self.events.append(event)

    def list(self, entity_id: str | None = None) -> list[AuditEvent]:
        events = [
            event for event in self.events if entity_id is None or event.entity_id == entity_id
        ]
        return sorted(events, key=lambda event: (event.created_at, event.id), reverse=True)


def test_audit_chain_verifies_and_detects_payload_tampering() -> None:
    repository = InMemoryAuditRepository()
    service = AuditService(repository)
    service.record(entity_id="finding-1", actor="officer", action="approve")
    service.record(entity_id="finding-2", actor="officer", action="reject")

    assert service.verify() == {
        "valid": True,
        "events_checked": 2,
        "first_invalid_event_id": None,
    }

    repository.events[0].comment = "altered after the fact"

    result = service.verify()
    assert result["valid"] is False
    assert result["first_invalid_event_id"] == repository.events[0].id


def test_audit_hash_is_stable_when_sqlite_drops_timezone_information() -> None:
    event = AuditEvent(
        id="event-1",
        entity_id="finding-1",
        actor="officer",
        action="approve",
    )
    naive_event = event.model_copy(update={"created_at": event.created_at.replace(tzinfo=None)})

    assert compute_audit_hash(event) == compute_audit_hash(naive_event)


def test_sql_audit_repository_persists_and_verifies_hash_chain(tmp_path, monkeypatch) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'audit.db'}")
    SQLModel.metadata.create_all(engine)
    monkeypatch.setattr(repositories, "engine", engine)
    repository = SqlAuditRepository()
    service = AuditService(repository)
    first = service.record(entity_id="finding-1", actor="officer", action="approve")
    second = service.record(entity_id="finding-2", actor="officer", action="reject")

    assert second.previous_hash == first.event_hash
    assert service.verify()["valid"] is True

    with Session(engine) as session:
        stored = session.get(AuditEventTable, first.id)
        assert stored is not None
        stored.comment = "modified in the database"
        session.add(stored)
        session.commit()

    verification = service.verify()
    assert verification["valid"] is False
    assert verification["first_invalid_event_id"] == first.id
    engine.dispose()
