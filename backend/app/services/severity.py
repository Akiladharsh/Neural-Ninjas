from app.domain.enums import Severity


def determine_severity(gap_text: str, has_deadline: bool) -> Severity:
    text = gap_text.casefold()
    if any(term in text for term in ("breach", "unauthorized", "mandatory", "not in place")):
        return Severity.CRITICAL if has_deadline else Severity.HIGH
    if any(term in text for term in ("missing", "incomplete", "not defined", "gap")):
        return Severity.HIGH if has_deadline else Severity.MEDIUM
    return Severity.MEDIUM if has_deadline else Severity.LOW
