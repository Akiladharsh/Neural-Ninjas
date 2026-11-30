from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from app.agents.orchestrator import RegulatoryPipeline
from app.core.exceptions import ResourceNotFoundError
from app.domain.models.finding import Finding
from app.domain.models.obligation import Obligation


class FakeDocuments:
    def __init__(self, documents: list[SimpleNamespace]) -> None:
        self.documents = documents

    def list(self) -> list[SimpleNamespace]:
        return self.documents


class FakeObligations:
    def list(self) -> list[SimpleNamespace]:
        return []

    def save_many(self, obligations: list[Obligation]) -> None:
        pass


class FakeFindings:
    def save(self, finding: Finding) -> None:
        pass


class FakeIngestion:
    def parse(self, content: bytes) -> list[dict[str, str | int]]:
        return []


class FakeExtractor:
    def __init__(self) -> None:
        self.document_ids: list[str] = []

    def extract(
        self,
        document_id: str,
        filename: str,
        clauses: list[dict[str, str | int]],
    ) -> list[Obligation]:
        self.document_ids.append(document_id)
        return []


def make_pipeline(
    documents: list[SimpleNamespace], upload_dir: Path
) -> tuple[RegulatoryPipeline, FakeExtractor]:
    pipeline = RegulatoryPipeline.__new__(RegulatoryPipeline)
    extractor = FakeExtractor()
    pipeline._documents = FakeDocuments(documents)
    pipeline._obligations = FakeObligations()
    pipeline._findings = FakeFindings()
    pipeline._ingestion = FakeIngestion()
    pipeline._extractor = extractor
    pipeline._upload_dir = upload_dir
    return pipeline, extractor


def test_pipeline_can_process_only_the_selected_document(tmp_path: Path) -> None:
    documents = [
        SimpleNamespace(id="large", filename="large.pdf"),
        SimpleNamespace(id="small", filename="small.pdf"),
    ]
    (tmp_path / "small.pdf").write_bytes(b"%PDF-")
    pipeline, extractor = make_pipeline(documents, tmp_path)

    result = pipeline.run(document_id="small")

    assert result == {"documents_processed": 1, "findings_created": 0}
    assert extractor.document_ids == ["small"]


def test_pipeline_rejects_an_unknown_document_id(tmp_path: Path) -> None:
    pipeline, _ = make_pipeline([], tmp_path)

    with pytest.raises(ResourceNotFoundError, match="was not found"):
        pipeline.run(document_id="missing")
