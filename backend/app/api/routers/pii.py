from fastapi import APIRouter

from app.api.schemas.requests import PIIScanRequest
from app.api.schemas.responses import PIIScanResponse
from app.application.pii_scan_service import PIIScanService

router = APIRouter(tags=["personal data"])


@router.post("/pii/scan", response_model=PIIScanResponse)
def scan_personal_data(request: PIIScanRequest) -> PIIScanResponse:
    findings = PIIScanService().scan(request.records)
    return PIIScanResponse(findings=findings, total_findings=len(findings))
