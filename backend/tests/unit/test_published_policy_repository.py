from pathlib import Path

import pytest
from sqlmodel import SQLModel, create_engine

from app.domain.enums import Severity
from app.domain.models.finding import Finding
from app.domain.models.obligation import Citation, Obligation
from app.infrastructure.persistence import (
    repositories,
    tables,  # noqa: F401
)
from app.infrastructure.persistence.repositories import SqlPublishedPolicyRepository


def test_published_policy_repository_publishes_and_withdraws_clause(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    database_path = tmp_path / "policy.db"
    engine = create_engine(f"sqlite:///{database_path}")
    SQLModel.metadata.create_all(engine)
    monkeypatch.setattr(repositories, "engine", engine)
    repository = SqlPublishedPolicyRepository()
    finding = Finding(
        id="finding-1",
        obligation=Obligation(
            id="obligation-1",
            source_document_id="document-1",
            summary="Retain evidence",
            action_required="Keep records",
            responsible_party="Operations",
            citation=Citation(
                document_name="source.pdf",
                clause_reference="Page 1",
                source_text="Keep records.",
            ),
            confidence=0.8,
        ),
        matched_policy="2",
        gap_summary="Gap",
        severity=Severity.HIGH,
        proposed_policy_text="Retain evidence for the required period.",
        owner_task="Assign the owner to keep records.",
        owner="Operations",
        confidence=0.8,
    )

    repository.publish(finding)

    assert repository.list_approved() == [
        {
            "finding_id": "finding-1",
            "policy_section_id": "2",
            "clause_text": "Retain evidence for the required period.",
        }
    ]

    repository.withdraw("finding-1")

    assert repository.list_approved() == []
