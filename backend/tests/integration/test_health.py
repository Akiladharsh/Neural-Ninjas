from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.api.routers import health
from app.main import app


def test_health_endpoint_returns_ok() -> None:
    with TestClient(app) as client:
        response = client.get("/api/v1/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["mode"] in {"llm", "offline"}
    assert set(body["counts"]) == {"documents", "obligations", "findings"}
    assert all(isinstance(value, int) for value in body["counts"].values())


def test_health_identifies_offline_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(health, "get_settings", lambda: SimpleNamespace(llm_provider="offline"))

    with TestClient(app) as client:
        response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["mode"] == "offline"


def test_qa_and_pii_routes_are_registered() -> None:
    with TestClient(app) as client:
        answer = client.post("/api/v1/qa", json={"question": "How is personal data handled?"})
        scan = client.post(
            "/api/v1/pii/scan",
            json={"records": [{"email": "person@example.com"}]},
        )
        circulars = client.get("/api/v1/circulars?bank_applicability=all")

    assert answer.status_code == 200
    assert answer.json()["sources"][0]["section_id"] == "4"
    assert scan.status_code == 200
    assert scan.json()["total_findings"] == 1
    assert "person@example.com" not in scan.text
    assert circulars.status_code == 200
