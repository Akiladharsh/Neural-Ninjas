from datetime import UTC, datetime

from pydantic import BaseModel, Field

from app.domain.enums import FindingStatus, Severity
from app.domain.models.obligation import Obligation


class Finding(BaseModel):
    id: str
    obligation: Obligation
    matched_policy: str | None = None
    matched_control: str | None = None
    gap_summary: str
    severity: Severity
    proposed_policy_text: str | None = None
    owner_task: str | None = None
    original_policy_text: str | None = None
    owner: str
    confidence: float = Field(ge=0, le=1)
    status: FindingStatus = FindingStatus.PENDING_REVIEW
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
