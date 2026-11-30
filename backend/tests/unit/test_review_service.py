import pytest

from app.application.review_service import ReviewService
from app.core.exceptions import InvalidReviewPayloadError, InvalidTransitionError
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


class PublishedPolicyRecorder:
    def __init__(self) -> None:
        self.published: list[Finding] = []
        self.withdrawn: list[str] = []

    def publish(self, finding: Finding) -> None:
        self.published.append(finding)

    def withdraw(self, finding_id: str) -> None:
        self.withdrawn.append(finding_id)

    def list_approved(self) -> list[dict[str, str]]:
        return []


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


def test_blank_edit_is_rejected_without_changing_finding_or_audit() -> None:
    findings, audit = FindingRepo(), AuditRecorder()
    service = ReviewService(findings, audit)  # type: ignore[arg-type]

    with pytest.raises(InvalidReviewPayloadError):
        service.review(
            "finding-1",
            ReviewAction.EDIT,
            "officer",
            "Clarify the draft.",
            {"proposed_policy_text": "  "},
        )

    assert findings.item.status == FindingStatus.PENDING_REVIEW
    assert audit.events == []


def test_nonblank_edit_is_saved_but_stays_pending_for_approval() -> None:
    findings, audit = FindingRepo(), AuditRecorder()
    service = ReviewService(findings, audit)  # type: ignore[arg-type]

    reviewed = service.review(
        "finding-1",
        ReviewAction.EDIT,
        "officer",
        "Clarify the draft.",
        {"proposed_policy_text": " Keep an evidence register. "},
    )

    assert reviewed.status == FindingStatus.PENDING_REVIEW
    assert reviewed.proposed_policy_text == "Keep an evidence register."
    assert audit.events[0]["action"] == ReviewAction.EDIT.value


def test_approval_publishes_policy_and_rejection_withdraws_it() -> None:
    findings, audit, policies = FindingRepo(), AuditRecorder(), PublishedPolicyRecorder()
    service = ReviewService(findings, audit, policies)  # type: ignore[arg-type]
    findings.item.proposed_policy_text = "Retain the evidence for the required period."

    service.review("finding-1", ReviewAction.APPROVE, "officer", "Approved.")

    assert [item.id for item in policies.published] == ["finding-1"]

    findings.item.status = FindingStatus.PENDING_REVIEW
    service.review("finding-1", ReviewAction.REJECT, "officer", "Withdraw.")

    assert policies.withdrawn == ["finding-1"]


def test_approval_rejects_missing_policy_clause() -> None:
    findings, audit, policies = FindingRepo(), AuditRecorder(), PublishedPolicyRecorder()
    service = ReviewService(findings, audit, policies)  # type: ignore[arg-type]

    with pytest.raises(InvalidReviewPayloadError, match="policy clause"):
        service.review("finding-1", ReviewAction.APPROVE, "officer", "Approve.")

    assert findings.item.status == FindingStatus.PENDING_REVIEW
    assert policies.published == []
    assert audit.events == []
