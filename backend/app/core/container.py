from pathlib import Path

from app.agents.orchestrator import RegulatoryPipeline
from app.application.audit_service import AuditService
from app.application.dashboard_service import DashboardService
from app.application.document_intake_service import DocumentIntakeService
from app.application.regulatory_qa_service import RegulatoryQAService
from app.application.review_service import ReviewService
from app.core.config import get_settings
from app.domain.ports.llm import LLMClient
from app.infrastructure.llm.azure_openai_client import AzureOpenAIClient
from app.infrastructure.llm.gemini_client import GeminiClient
from app.infrastructure.llm.offline_client import OfflineLLMClient
from app.infrastructure.llm.openai_client import OpenAIClient
from app.infrastructure.persistence.repositories import (
    SqlAuditRepository,
    SqlDocumentRepository,
    SqlFindingRepository,
    SqlObligationRepository,
    SqlPublishedPolicyRepository,
)


def create_llm_client() -> LLMClient | None:
    settings = get_settings()
    if settings.llm_provider == "openai":
        return OpenAIClient()
    if settings.llm_provider == "gemini":
        return GeminiClient()
    if settings.llm_provider == "offline":
        return None
    return AzureOpenAIClient()


def create_pipeline(llm_client: LLMClient | None = None) -> RegulatoryPipeline:
    if llm_client is None:
        llm_client = create_llm_client()
    if llm_client is None:
        llm_client = OfflineLLMClient()
    return RegulatoryPipeline(
        llm_client,
        SqlDocumentRepository(),
        SqlObligationRepository(),
        SqlFindingRepository(),
    )


def create_review_service() -> ReviewService:
    return ReviewService(
        SqlFindingRepository(),
        AuditService(SqlAuditRepository()),
        SqlPublishedPolicyRepository(),
    )


def create_dashboard_service() -> DashboardService:
    return DashboardService(SqlFindingRepository())


def create_document_intake_service() -> DocumentIntakeService:
    return DocumentIntakeService(SqlDocumentRepository())


def create_regulatory_qa_service() -> RegulatoryQAService:
    return RegulatoryQAService(
        SqlDocumentRepository(),
        SqlObligationRepository(),
        SqlFindingRepository(),
        Path(get_settings().upload_dir),
        llm_client=create_llm_client(),
    )
