import hashlib
from pathlib import Path
from uuid import uuid4

from app.agents.ingestion import DocumentIngestionAgent
from app.core.config import get_settings
from app.domain.enums import BankApplicability
from app.domain.models.document import RegulatoryDocument
from app.domain.ports.document_repository import DocumentRepository


class DocumentIntakeService:
    def __init__(
        self,
        repository: DocumentRepository,
        ingestion_agent: DocumentIngestionAgent | None = None,
    ) -> None:
        self._repository = repository
        self._ingestion = ingestion_agent or DocumentIngestionAgent()

    def ingest(
        self,
        filename: str,
        content: bytes,
        bank_applicability: BankApplicability = BankApplicability.ALL,
    ) -> tuple[RegulatoryDocument, int]:
        clauses = self._ingestion.parse(content)
        document = RegulatoryDocument(
            id=str(uuid4()),
            filename=filename,
            content_hash=hashlib.sha256(content).hexdigest(),
            bank_applicability=bank_applicability,
        )
        upload_dir = Path(get_settings().upload_dir)
        upload_dir.mkdir(parents=True, exist_ok=True)
        (upload_dir / f"{document.id}.pdf").write_bytes(content)
        self._repository.save(document)
        return document, len(clauses)
