from hashlib import sha256
from pathlib import Path

from app.core.container import create_document_intake_service, create_pipeline
from app.infrastructure.persistence.db import create_db_and_tables
from app.infrastructure.persistence.repositories import SqlDocumentRepository

SAMPLE_DIR = Path(__file__).parents[1] / "app" / "data" / "regulatory_samples"


def main() -> None:
    create_db_and_tables()
    pdf_paths = sorted(SAMPLE_DIR.glob("*.pdf"))
    if not pdf_paths:
        raise FileNotFoundError(f"No sample PDFs found in {SAMPLE_DIR}.")

    repository = SqlDocumentRepository()
    existing_hashes = {document.content_hash for document in repository.list()}
    intake = create_document_intake_service()
    added = 0
    for pdf_path in pdf_paths:
        content = pdf_path.read_bytes()
        content_hash = sha256(content).hexdigest()
        if content_hash in existing_hashes:
            print(f"Already ingested: {pdf_path.name}")
            continue
        _, clause_count = intake.ingest(pdf_path.name, content)
        existing_hashes.add(content_hash)
        added += 1
        print(f"Ingested {pdf_path.name}: {clause_count} clauses")

    result = create_pipeline().run()
    print(
        f"Official sample seed complete: {added} new documents, "
        f"{result['documents_processed']} processed, "
        f"{result['findings_created']} findings created."
    )


if __name__ == "__main__":
    main()
