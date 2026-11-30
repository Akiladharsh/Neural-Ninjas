import hashlib
import re
from pathlib import Path
from typing import Any, ClassVar, cast

import chromadb

from app.core.constants import VECTOR_COLLECTION_NAME, VECTOR_EMBEDDING_DIMENSIONS
from app.domain.ports.vector_store import VectorStore


class ChromaVectorStore(VectorStore):
    _generic_terms: ClassVar[set[str]] = {
        "a",
        "an",
        "and",
        "are",
        "by",
        "entity",
        "for",
        "in",
        "is",
        "it",
        "make",
        "may",
        "must",
        "of",
        "on",
        "or",
        "regulated",
        "review",
        "shall",
        "should",
        "the",
        "to",
        "with",
    }

    def __init__(self, path: Path) -> None:
        client = cast(Any, chromadb).PersistentClient(path=str(path))
        self._collection = client.get_or_create_collection(
            name=VECTOR_COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
            embedding_function=None,
        )

    def add_documents(self, documents: list[dict[str, str]]) -> None:
        if not documents:
            return
        self._collection.upsert(
            ids=[item["id"] for item in documents],
            documents=[item["text"] for item in documents],
            metadatas=[
                {key: value for key, value in item.items() if key not in {"id", "text"}}
                for item in documents
            ],
            embeddings=[self._embed(item["text"]) for item in documents],
        )

    def replace_documents(self, documents: list[dict[str, str]]) -> None:
        existing_ids = self._collection.get()["ids"]
        if existing_ids:
            self._collection.delete(ids=existing_ids)
        self.add_documents(documents)

    def search(self, query: str, limit: int = 5) -> list[dict[str, str]]:
        result = self._collection.query(
            query_embeddings=[self._embed(query)],
            n_results=limit,
            include=["documents", "metadatas", "distances"],
        )
        documents = result["documents"][0] or []
        metadatas = result["metadatas"][0] or []
        distances = result["distances"][0] or []
        matches: list[dict[str, str]] = []
        for document, metadata, distance in zip(documents, metadatas, distances, strict=True):
            item = {str(key): str(value) for key, value in (metadata or {}).items()}
            item["text"] = str(document)
            item["similarity"] = str(max(0.0, min(1.0, 1.0 - float(distance))))
            matches.append(item)
        return matches

    @staticmethod
    def _embed(text: str) -> list[float]:
        vector = [0.0] * VECTOR_EMBEDDING_DIMENSIONS
        tokens = (
            set(re.findall(r"[a-z0-9]{2,}", text.casefold())) - ChromaVectorStore._generic_terms
        )
        for token in tokens:
            index = int.from_bytes(hashlib.sha256(token.encode("utf-8")).digest()[:4], "big")
            vector[index % VECTOR_EMBEDDING_DIMENSIONS] += 1.0
        magnitude = sum(value * value for value in vector) ** 0.5
        return [value / magnitude for value in vector] if magnitude else vector
