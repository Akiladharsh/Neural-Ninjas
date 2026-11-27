from app.agents.orchestrator import RegulatoryPipeline
from app.application.audit_service import AuditService
from app.application.dashboard_service import DashboardService
from app.application.document_intake_service import DocumentIntakeService
from app.application.review_service import ReviewService
from app.domain.ports.llm import LLMClient
from app.infrastructure.llm.azure_openai_client import AzureOpenAIClient
from app.infrastructure.persistence.repositories import (
    SqlAuditRepository,
    SqlDocumentRepository,
    SqlFindingRepository,
    SqlObligationRepository,
)


def create_pipeline(llm_client: LLMClient | None = None) -> RegulatoryPipeline:
    return RegulatoryPipeline(
        llm_client or AzureOpenAIClient(),
        SqlDocumentRepository(),
        SqlObligationRepository(),
        SqlFindingRepository(),
    )


def create_review_service() -> ReviewService:
    return ReviewService(SqlFindingRepository(), AuditService(SqlAuditRepository()))


def create_dashboard_service() -> DashboardService:
    return DashboardService(SqlFindingRepository())


def create_document_intake_service() -> DocumentIntakeService:
    return DocumentIntakeService(SqlDocumentRepository())
