from app.application.audit_service import AuditService
from app.core.exceptions import (
    InvalidReviewPayloadError,
    InvalidTransitionError,
    ResourceNotFoundError,
)
from app.domain.enums import FindingStatus, ReviewAction
from app.domain.models.finding import Finding
from app.domain.ports.repositories import FindingRepository


class ReviewService:
    def __init__(
        self,
        findings: FindingRepository,
        audit: AuditService,
    ) -> None:
        self._findings = findings
        self._audit = audit

    def review(
        self,
        finding_id: str,
        action: ReviewAction,
        actor: str,
        comment: str,
        edited_payload: dict[str, str] | None = None,
    ) -> Finding:
        finding = self._findings.get(finding_id)
        if finding is None:
            raise ResourceNotFoundError(f"Finding {finding_id} was not found.")
        if finding.status != FindingStatus.PENDING_REVIEW:
            raise InvalidTransitionError("Only findings pending review can be changed.")
        before = finding.model_dump(mode="json")
        if action == ReviewAction.APPROVE:
            finding.status = FindingStatus.APPROVED
        elif action == ReviewAction.REJECT:
            finding.status = FindingStatus.REJECTED
        elif action == ReviewAction.EDIT:
            if not edited_payload:
                raise InvalidReviewPayloadError("edited_payload is required when action is edit.")
            for field, value in edited_payload.items():
                if field not in {"gap_summary", "proposed_policy_text", "owner"}:
                    raise InvalidReviewPayloadError(f"Field {field!r} cannot be edited.")
                setattr(finding, field, value)
            finding.status = FindingStatus.EDITED
        self._findings.save(finding)
        self._audit.record(
            entity_id=finding.id,
            actor=actor,
            action=action.value,
            comment=comment,
            before_payload=before,
            after_payload=finding.model_dump(mode="json"),
        )
        return finding
