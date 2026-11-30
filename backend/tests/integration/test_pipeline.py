import pytest
from fastapi.testclient import TestClient

from app.api.routers import ingest
from app.main import app


def test_pipeline_route_accepts_a_document_id(monkeypatch: pytest.MonkeyPatch) -> None:
    requested_ids: list[str | None] = []

    class FakePipeline:
        def run(self, document_id: str | None = None) -> dict[str, int]:
            requested_ids.append(document_id)
            return {"documents_processed": 1, "findings_created": 0}

    monkeypatch.setattr(ingest, "create_pipeline", FakePipeline)

    with TestClient(app) as client:
        response = client.post("/api/v1/pipeline/run?document_id=small-doc")

    assert response.status_code == 200
    assert response.json() == {"documents_processed": 1, "findings_created": 0}
    assert requested_ids == ["small-doc"]
