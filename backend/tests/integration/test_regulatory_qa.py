import pytest
from fastapi.testclient import TestClient

from app.api.routers import qa
from app.main import app


def test_regulatory_qa_route_accepts_document_scope(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[str, str | None]] = []

    class FakeRegulatoryQAService:
        def answer(self, question: str, document_id: str | None = None) -> dict[str, object]:
            calls.append((question, document_id))
            return {
                "answer": "The selected source says ...",
                "sources": [
                    {
                        "source_id": "S1",
                        "document_id": "doc-1",
                        "document_name": "sample.pdf",
                        "clause_reference": "Direction 6",
                        "page_number": 2,
                        "excerpt": "The entity must retain records.",
                    }
                ],
                "findings": [],
            }

    monkeypatch.setattr(qa, "create_regulatory_qa_service", FakeRegulatoryQAService)

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/qa/regulations",
            json={"question": "What does Direction 6 require?", "document_id": "doc-1"},
        )

    assert response.status_code == 200
    assert response.json()["sources"][0]["clause_reference"] == "Direction 6"
    assert calls == [("What does Direction 6 require?", "doc-1")]
