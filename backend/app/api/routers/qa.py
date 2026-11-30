from pathlib import Path

from fastapi import APIRouter

from app.api.schemas.requests import QARequest, RegulatoryQARequest
from app.api.schemas.responses import QAResponse, RegulatoryQAResponse
from app.application.qa_service import PolicyQAService
from app.core.container import create_regulatory_qa_service
from app.infrastructure.persistence.repositories import SqlPublishedPolicyRepository

router = APIRouter(tags=["employee Q&A"])


@router.post("/qa", response_model=QAResponse)
def answer_policy_question(request: QARequest) -> QAResponse:
    handbook_path = Path(__file__).parents[2] / "data" / "policies" / "handbook.md"
    result = PolicyQAService(handbook_path, SqlPublishedPolicyRepository()).answer(request.question)
    return QAResponse.model_validate(result)


@router.post("/qa/regulations", response_model=RegulatoryQAResponse)
def answer_regulatory_question(request: RegulatoryQARequest) -> RegulatoryQAResponse:
    result = create_regulatory_qa_service().answer(
        request.question,
        document_id=request.document_id,
    )
    return RegulatoryQAResponse.model_validate(result)
