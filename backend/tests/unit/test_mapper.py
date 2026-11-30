from pathlib import Path

import pytest

from app.agents.mapper import ObligationMapperAgent
from app.domain.models.obligation import Citation, Obligation
from app.infrastructure.vectorstore.chroma_store import ChromaVectorStore


@pytest.mark.parametrize(
    ("text", "expected_policy", "expected_control"),
    [
        (
            "A regulated entity must retain access-review evidence for critical systems.",
            "2",
            "CTRL-ACCESS-01",
        ),
        (
            "A regulated entity must review third-party privacy safeguards periodically.",
            "6",
            "CTRL-VENDOR-01",
        ),
    ],
)
def test_mapper_prefers_specific_policy_and_linked_control(
    tmp_path: Path,
    text: str,
    expected_policy: str,
    expected_control: str,
) -> None:
    data_dir = Path(__file__).parents[2] / "app" / "data"
    mapper = ObligationMapperAgent(
        data_dir / "policies" / "handbook.md",
        data_dir / "controls" / "controls.xlsx",
        ChromaVectorStore(tmp_path / "chroma"),
    )
    obligation = Obligation(
        id="obligation-1",
        source_document_id="document-1",
        summary=text,
        action_required=text,
        responsible_party="Operations",
        citation=Citation(
            document_name="source.pdf",
            clause_reference="Page 1",
            source_text=text,
        ),
        confidence=0.8,
    )

    mapping = mapper.map(obligation)

    assert mapping["policy_id"] == expected_policy
    assert mapping["control_id"] == expected_control
