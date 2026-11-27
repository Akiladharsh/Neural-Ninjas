from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.api.schemas.responses import IngestResponse, PipelineResponse
from app.core.config import get_settings
from app.core.constants import BYTES_PER_MEGABYTE
from app.core.container import create_document_intake_service, create_pipeline

router = APIRouter(tags=["ingestion"])


@router.post("/ingest", response_model=IngestResponse, status_code=201)
async def ingest_pdf(file: Annotated[UploadFile, File()]) -> IngestResponse:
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
    )
    return IngestResponse(document=document, clauses_found=clauses_found)


@router.post("/pipeline/run", response_model=PipelineResponse)
def run_pipeline() -> PipelineResponse:
    return PipelineResponse(**create_pipeline().run())
