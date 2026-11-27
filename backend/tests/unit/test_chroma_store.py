from pathlib import Path

from app.infrastructure.vectorstore.chroma_store import ChromaVectorStore


def test_chroma_vector_store_upserts_and_retrieves_documents(tmp_path: Path) -> None:
    store = ChromaVectorStore(tmp_path / "chroma")
    store.add_documents(
        [
            {
                "id": "policy:retention",
                "text": "Personal data retention and deletion schedule",
                "kind": "policy",
                "identifier": "4",
            }
        ]
    )

    matches = store.search("personal data deletion", limit=3)

    assert matches[0]["identifier"] == "4"
    assert matches[0]["kind"] == "policy"
    assert 0.0 <= float(matches[0]["similarity"]) <= 1.0
