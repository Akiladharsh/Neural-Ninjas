from app.domain.models.obligation import Obligation
from app.services.confidence import calculate_confidence
from app.services.severity import determine_severity


class GapAnalyzerAgent:
    def analyze(
        self, obligation: Obligation, mapping: dict[str, str | float | None]
    ) -> dict[str, object]:
        citation_verified = bool(
            obligation.citation.clause_reference and obligation.citation.source_text.strip()
        )
        confidence = calculate_confidence(
            obligation.confidence,
            float(mapping["retrieval_similarity"] or 0.0),
            citation_verified,
        )
        gap_summary = str(mapping["gap_summary"])
        severity = determine_severity(gap_summary, obligation.deadline is not None)
        return {
            "gap_summary": gap_summary,
            "severity": severity,
            "confidence": confidence,
            "citation_verified": citation_verified,
        }
