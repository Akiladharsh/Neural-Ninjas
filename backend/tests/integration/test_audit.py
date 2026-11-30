from fastapi.testclient import TestClient

from app.main import app


def test_audit_verification_endpoint_returns_chain_status() -> None:
    with TestClient(app) as client:
        response = client.get("/api/v1/audit/verify")

    assert response.status_code == 200
    result = response.json()
    assert result["valid"] is True
    assert isinstance(result["events_checked"], int)
    assert result["first_invalid_event_id"] is None
