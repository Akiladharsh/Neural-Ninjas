from typing import Protocol

from app.domain.models.document import RegulatoryDocument


class DocumentRepository(Protocol):
    def save(self, document: RegulatoryDocument) -> None: ...

    def list(self) -> list[RegulatoryDocument]: ...
