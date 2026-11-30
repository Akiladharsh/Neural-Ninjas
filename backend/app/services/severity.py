from datetime import date

from app.domain.enums import Severity


def determine_severity(
    gap_text: str,
    deadline: date | None,
    *,
    today: date | None = None,
) -> Severity:
    text = gap_text.casefold()
    current_date = today or date.today()
    days_remaining = (deadline - current_date).days if deadline else None
    high_impact_gap = any(
        term in text
        for term in (
            "breach",
            "unauthorized",
            "mandatory",
            "not in place",
            "no sufficiently relevant",
            "no policy",
            "no control",
        )
    )
    identified_gap = high_impact_gap or any(
        term in text for term in ("missing", "incomplete", "not defined", "gap", "partial")
    )
    if high_impact_gap and days_remaining is not None and days_remaining <= 7:
        return Severity.CRITICAL
    if high_impact_gap:
        return Severity.HIGH
    if identified_gap and days_remaining is not None and days_remaining <= 30:
        return Severity.HIGH
    if identified_gap:
        return Severity.MEDIUM
    return Severity.LOW
