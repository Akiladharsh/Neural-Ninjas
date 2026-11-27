import pytest

from app.application.review_service import ReviewService
from app.core.exceptions import InvalidTransitionError
from app.domain.enums import FindingStatus, ReviewAction, Severity
from app.domain.models.finding import Finding
from app.domain.models.obligation import Citation, Obligation


class FindingRepo:
    def __init__(self) -> None:
        self.item = Finding(
            id="finding-1",
            obligation=Obligation(
                id="obligation-1",
                source_document_id="document-1",
                summary="Keep evidence",
                action_required="Retain evidence",
                responsible_party="Operations",
                citation=Citation(
                    document_name="training.pdf",
                    clause_reference="1",
                    source_text="Clause text",
                ),
                confidence=0.8,
            ),
            gap_summary="Gap",
            severity=Severity.MEDIUM,
            owner="Operations",
            confidence=0.72,
        )

    def get(self, finding_id: str) -> Finding | None:
        return self.item if self.item.id == finding_id else None

    def save(self, finding: Finding) -> None:
        self.item = finding


class AuditRecorder:
    def __init__(self) -> None:
        self.events: list[dict[str, object]] = []

    def record(self, **kwargs: object) -> None:
        self.events.append(kwargs)


def test_review_approval_records_comment_and_audit() -> None:
    findings, audit = FindingRepo(), AuditRecorder()
    service = ReviewService(findings, audit)  # type: ignore[arg-type]

    reviewed = service.review("finding-1", ReviewAction.APPROVE, "officer", "Verified citation.")

    assert reviewed.status == FindingStatus.APPROVED
    assert len(audit.events) == 1
    assert audit.events[0]["comment"] == "Verified citation."


def test_completed_review_cannot_be_changed_again() -> None:
    findings, audit = FindingRepo(), AuditRecorder()
    service = ReviewService(findings, audit)  # type: ignore[arg-type]
    service.review("finding-1", ReviewAction.REJECT, "officer", "Not applicable.")

    with pytest.raises(InvalidTransitionError):
        service.review("finding-1", ReviewAction.APPROVE, "officer", "Reconsidered.")
