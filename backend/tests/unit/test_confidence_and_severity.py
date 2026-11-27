from app.domain.enums import Severity
from app.services.confidence import calculate_confidence
from app.services.severity import determine_severity


def test_confidence_uses_weighted_inputs() -> None:
    assert calculate_confidence(0.8, 0.5, True) == 0.72


def test_severity_escalates_unimplemented_deadline_gap() -> None:
    assert determine_severity("No control is in place; gap identified", True) == Severity.HIGH
