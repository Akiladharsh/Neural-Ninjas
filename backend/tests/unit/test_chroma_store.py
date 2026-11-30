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


def test_specific_privacy_terms_outweigh_generic_review_terms(tmp_path: Path) -> None:
    store = ChromaVectorStore(tmp_path / "chroma")
    store.add_documents(
        [
            {
                "id": "control:access",
                "text": "Periodic access review for critical systems and retain evidence.",
                "kind": "control",
                "identifier": "CTRL-ACCESS",
            },
            {
                "id": "control:vendor",
                "text": "Assess third party vendor privacy safeguards and evidence collection.",
                "kind": "control",
                "identifier": "CTRL-VENDOR",
            },
        ]
    )

    matches = store.search(
        "review third party privacy safeguards and retain evidence",
        limit=2,
    )

    assert matches[0]["identifier"] == "CTRL-VENDOR"
