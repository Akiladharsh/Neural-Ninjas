from datetime import date, timedelta

from app.domain.enums import Severity
from app.services.confidence import calculate_confidence
from app.services.severity import determine_severity


def test_confidence_uses_weighted_inputs() -> None:
    assert calculate_confidence(0.8, 0.5, True) == 0.72


def test_unmapped_obligation_is_high_severity_without_deadline() -> None:
    assert (
        determine_severity("No sufficiently relevant policy or control was identified.", None)
        == Severity.HIGH
    )


def test_deadline_within_a_week_escalates_high_impact_gap_to_critical() -> None:
    today = date(2026, 11, 29)

    assert (
        determine_severity(
            "No control is in place.",
            today + timedelta(days=7),
            today=today,
        )
        == Severity.CRITICAL
    )


def test_expired_deadline_is_critical_for_high_impact_gap() -> None:
    today = date(2026, 11, 29)

    assert determine_severity("Breach", today - timedelta(days=1), today=today) == Severity.CRITICAL
