from app.application.pii_scan_service import PIIScanService


def test_scan_reports_categories_without_returning_sensitive_values() -> None:
    records = [
        {
            "customer_email": "customer@example.com",
            "mobile": "9876543210",
            "note": "No personal data here.",
        }
    ]

    findings = PIIScanService().scan(records)

    assert len(findings) == 2
    assert all("customer@example.com" not in str(item) for item in findings)
    assert all("9876543210" not in str(item) for item in findings)
