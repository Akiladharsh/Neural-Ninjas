from pydantic import BaseModel

from app.domain.enums import Severity
from app.domain.models.audit import AuditEvent
from app.domain.models.document import RegulatoryDocument
from app.domain.models.finding import Finding
from app.domain.models.obligation import Obligation


class IngestResponse(BaseModel):
    document: RegulatoryDocument
    clauses_found: int


class CircularResponse(RegulatoryDocument):
    obligations_count: int
    processed: bool


class QAResponse(BaseModel):
    answer: str
    sources: list[dict[str, str]]


class RegulatoryQASource(BaseModel):
    source_id: str
    document_id: str
    document_name: str
    clause_reference: str
    page_number: int
    excerpt: str


class RegulatoryQAFinding(BaseModel):
    finding_id: str
    summary: str
    gap_summary: str
    severity: Severity
    owner: str
    confidence: float
    status: str
    matched_policy: str | None
    matched_control: str | None
    owner_task: str | None


class RegulatoryQAResponse(BaseModel):
    answer: str
    sources: list[RegulatoryQASource]
    findings: list[RegulatoryQAFinding]


class PIIScanResponse(BaseModel):
    findings: list[dict[str, object]]
    total_findings: int


class PipelineResponse(BaseModel):
    documents_processed: int
    findings_created: int


class FindingResponse(Finding):
    pass


class ObligationResponse(Obligation):
    pass


class AuditEventResponse(AuditEvent):
    pass


class DeadlineResponse(BaseModel):
    finding_id: str
    summary: str
    deadline: str
    severity: Severity


class DashboardResponse(BaseModel):
    total_findings: int
    by_status: dict[str, int]
    by_severity: dict[str, int]
    upcoming_deadlines: list[DeadlineResponse]
    open_obligations: list[FindingResponse]
