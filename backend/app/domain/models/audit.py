from datetime import UTC, datetime

from pydantic import BaseModel, Field


class AuditEvent(BaseModel):
    id: str
    entity_id: str
    actor: str
    action: str
    comment: str | None = None
    before_payload: dict[str, object] | None = None
    after_payload: dict[str, object] | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
