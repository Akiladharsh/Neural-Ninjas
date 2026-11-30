from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.api.schemas.responses import CircularResponse, IngestResponse, PipelineResponse
from app.core.config import get_settings
from app.core.constants import BYTES_PER_MEGABYTE
from app.core.container import create_document_intake_service, create_pipeline
from app.domain.enums import BankApplicability
from app.infrastructure.persistence.repositories import (
    SqlDocumentRepository,
    SqlObligationRepository,
)

router = APIRouter(tags=["ingestion"])


@router.post("/ingest", response_model=IngestResponse, status_code=201)
@router.post("/ingest/upload", response_model=IngestResponse, status_code=201)
async def ingest_pdf(
    file: Annotated[UploadFile, File()],
    bank_applicability: Annotated[BankApplicability, Form()] = BankApplicability.ALL,
) -> IngestResponse:
    settings = get_settings()
    if Path(file.filename or "").suffix.casefold() != ".pdf":
        raise HTTPException(status_code=415, detail="Only PDF documents are supported.")
    max_bytes = settings.max_upload_mb * BYTES_PER_MEGABYTE
    content = await file.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=413, detail="Uploaded PDF exceeds the configured size limit."
        )
    if not content.startswith(b"%PDF-"):
        raise HTTPException(status_code=415, detail="The uploaded file is not a valid PDF.")
    document, clauses_found = create_document_intake_service().ingest(
        Path(file.filename or "regulation.pdf").name,
        content,
        bank_applicability,
    )
    return IngestResponse(document=document, clauses_found=clauses_found)


@router.get("/circulars", response_model=list[CircularResponse])
def list_circulars(
    bank_applicability: BankApplicability | None = None,
) -> list[CircularResponse]:
    documents = SqlDocumentRepository().list()
    obligations = SqlObligationRepository().list()
    obligations_by_document: dict[str, int] = {}
    for obligation in obligations:
        obligations_by_document[obligation.source_document_id] = (
            obligations_by_document.get(obligation.source_document_id, 0) + 1
        )
    return [
        CircularResponse(
            **document.model_dump(),
            obligations_count=obligations_by_document.get(document.id, 0),
            processed=document.id in obligations_by_document,
        )
        for document in documents
        if bank_applicability is None or document.bank_applicability == bank_applicability
    ]


@router.post("/pipeline/run", response_model=PipelineResponse)
def run_pipeline(document_id: str | None = None) -> PipelineResponse:
    return PipelineResponse(**create_pipeline().run(document_id=document_id))
