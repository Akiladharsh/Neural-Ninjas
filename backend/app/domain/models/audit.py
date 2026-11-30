import hashlib
import json
from datetime import UTC, datetime

from pydantic import BaseModel, Field

GENESIS_HASH = "0" * 64


class AuditEvent(BaseModel):
    id: str
    entity_id: str
    actor: str
    action: str
    comment: str | None = None
    before_payload: dict[str, object] | None = None
    after_payload: dict[str, object] | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    previous_hash: str = GENESIS_HASH
    event_hash: str = ""


def compute_audit_hash(event: AuditEvent) -> str:
    payload = event.model_dump(mode="json", exclude={"event_hash"})
    created_at = event.created_at
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=UTC)
    else:
        created_at = created_at.astimezone(UTC)
    payload["created_at"] = created_at.isoformat()
    canonical_payload = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical_payload.encode("utf-8")).hexdigest()
