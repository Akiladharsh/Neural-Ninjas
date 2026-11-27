from typing import Annotated

from fastapi import APIRouter, Query

from app.api.schemas.responses import FindingResponse
from app.core.exceptions import ResourceNotFoundError
from app.domain.enums import FindingStatus, Severity
from app.infrastructure.persistence.repositories import SqlFindingRepository

router = APIRouter(tags=["findings"])


@router.get("/findings", response_model=list[FindingResponse])
def list_findings(
    status: Annotated[FindingStatus | None, Query()] = None,
    severity: Annotated[Severity | None, Query()] = None,
) -> list[FindingResponse]:
    findings = SqlFindingRepository().list(
        status.value if status else None, severity.value if severity else None
    )
    return [FindingResponse.model_validate(item.model_dump()) for item in findings]


@router.get("/findings/{finding_id}", response_model=FindingResponse)
def get_finding(finding_id: str) -> FindingResponse:
    finding = SqlFindingRepository().get(finding_id)
    if finding is None:
        raise ResourceNotFoundError(f"Finding {finding_id} was not found.")
    return FindingResponse.model_validate(finding.model_dump())
