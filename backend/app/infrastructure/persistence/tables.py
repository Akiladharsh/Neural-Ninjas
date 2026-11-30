from datetime import UTC, datetime

from sqlmodel import Field, SQLModel

from app.domain.enums import BankApplicability, FindingStatus, Severity


class DocumentTable(SQLModel, table=True):
    id: str = Field(primary_key=True)
    filename: str
    content_hash: str
    uploaded_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    bank_applicability: BankApplicability = BankApplicability.ALL


class ObligationTable(SQLModel, table=True):
    id: str = Field(primary_key=True)
    source_document_id: str = Field(index=True)
    data_json: str
    summary: str
    action_required: str
    responsible_party: str
    deadline: str | None = None
    citation_json: str
    confidence: float


class FindingTable(SQLModel, table=True):
    id: str = Field(primary_key=True)
    obligation_id: str = Field(index=True)
    data_json: str
    matched_policy: str | None = None
    matched_control: str | None = None
    gap_summary: str
    severity: Severity
    proposed_policy_text: str | None = None
    original_policy_text: str | None = None
    owner: str
    confidence: float
    status: FindingStatus = FindingStatus.PENDING_REVIEW
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class AuditEventTable(SQLModel, table=True):
    id: str = Field(primary_key=True)
    entity_id: str = Field(index=True)
    actor: str
    action: str
    comment: str | None = None
    before_payload: str | None = None
    after_payload: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    previous_hash: str
    event_hash: str


class PublishedPolicyTable(SQLModel, table=True):
    finding_id: str = Field(primary_key=True)
    policy_section_id: str | None = None
    clause_text: str
    published_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
