from fastapi import APIRouter

from app.api.schemas.requests import ReviewRequest
from app.api.schemas.responses import FindingResponse
from app.core.container import create_review_service

router = APIRouter(tags=["review"])


@router.post("/findings/{finding_id}/review", response_model=FindingResponse)
def review_finding(finding_id: str, request: ReviewRequest) -> FindingResponse:
    finding = create_review_service().review(
        finding_id=finding_id,
        action=request.action,
        actor=request.actor,
        comment=request.comment,
        edited_payload=request.edited_payload,
    )
    return FindingResponse.model_validate(finding.model_dump())
