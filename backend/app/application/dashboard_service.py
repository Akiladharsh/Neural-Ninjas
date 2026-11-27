from datetime import date

from app.domain.enums import FindingStatus, Severity
from app.domain.ports.repositories import FindingRepository


class DashboardService:
    def __init__(self, findings: FindingRepository) -> None:
        self._findings = findings

    def summary(self) -> dict[str, object]:
        findings = self._findings.list()
        by_status = {status.value: 0 for status in FindingStatus}
        by_severity = {severity.value: 0 for severity in Severity}
        upcoming: list[dict[str, object]] = []
        for finding in findings:
            by_status[finding.status.value] += 1
            by_severity[finding.severity.value] += 1
            deadline = finding.obligation.deadline
            if (
                deadline
                and deadline >= date.today()
                and finding.status == FindingStatus.PENDING_REVIEW
            ):
                upcoming.append(
                    {
                        "finding_id": finding.id,
                        "summary": finding.obligation.summary,
                        "deadline": deadline.isoformat(),
                        "severity": finding.severity.value,
                    }
                )
        upcoming.sort(key=lambda item: str(item["deadline"]))
        return {
            "total_findings": len(findings),
            "by_status": by_status,
            "by_severity": by_severity,
            "upcoming_deadlines": upcoming[:10],
            "open_obligations": [
                finding.model_dump(mode="json")
                for finding in findings
                if finding.status == FindingStatus.PENDING_REVIEW
            ],
        }
