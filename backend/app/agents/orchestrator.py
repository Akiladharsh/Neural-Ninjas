from pathlib import Path
from uuid import uuid4

from app.agents.drafter import ActionDrafterAgent
from app.agents.gap_analyzer import GapAnalyzerAgent
from app.agents.ingestion import DocumentIngestionAgent
from app.agents.mapper import ObligationMapperAgent
from app.agents.obligation_extractor import ObligationExtractorAgent
from app.core.config import get_settings
from app.core.exceptions import ResourceNotFoundError
from app.domain.models.finding import Finding
from app.domain.ports.document_repository import DocumentRepository
from app.domain.ports.llm import LLMClient
from app.domain.ports.repositories import FindingRepository, ObligationRepository
from app.infrastructure.vectorstore.chroma_store import ChromaVectorStore


class RegulatoryPipeline:
    def __init__(
        self,
        llm_client: LLMClient,
        documents: DocumentRepository,
        obligations_repository: ObligationRepository,
        findings_repository: FindingRepository,
    ) -> None:
        self._documents = documents
        self._obligations = obligations_repository
        self._findings = findings_repository
        self._ingestion = DocumentIngestionAgent()
        self._extractor = ObligationExtractorAgent(
            llm_client, Path(__file__).parents[1] / "prompts" / "extract_obligations.md"
        )
        data_dir = Path(__file__).parents[1] / "data"
        self._mapper = ObligationMapperAgent(
            data_dir / "policies" / "handbook.md",
            data_dir / "controls" / "controls.xlsx",
            ChromaVectorStore(Path(get_settings().chroma_path)),
        )
        self._gap_analyzer = GapAnalyzerAgent()
        self._drafter = ActionDrafterAgent()
        self._upload_dir = Path(get_settings().upload_dir)

    def run(self, document_id: str | None = None) -> dict[str, int]:
        documents = self._documents.list()
        if document_id is not None:
            documents = [document for document in documents if document.id == document_id]
            if not documents:
                raise ResourceNotFoundError(f"Regulatory document {document_id!r} was not found.")
        existing_ids = {item.source_document_id for item in self._obligations.list()}
        processed_documents = 0
        created_findings = 0
        for document in documents:
            if document.id in existing_ids:
                continue
            pdf_path = self._upload_dir / f"{document.id}.pdf"
            if not pdf_path.is_file():
                raise ResourceNotFoundError(f"Uploaded PDF for {document.filename} is unavailable.")
            clauses = self._ingestion.parse(pdf_path.read_bytes())
            obligations = self._extractor.extract(document.id, document.filename, clauses)
            findings: list[Finding] = []
            for obligation in obligations:
                mapping = self._mapper.map(obligation)
                analysis = self._gap_analyzer.analyze(obligation, mapping)
                policy_text = mapping["policy_text"]
                draft = self._drafter.draft(
                    obligation, policy_text if isinstance(policy_text, str) else None
                )
                confidence = analysis["confidence"]
                if not isinstance(confidence, (int, float)):
                    raise TypeError("Gap analysis returned an invalid confidence score.")
                finding = Finding(
                    id=str(uuid4()),
                    obligation=obligation,
                    matched_policy=str(mapping["policy_id"]) if mapping["policy_id"] else None,
                    matched_control=str(mapping["control_id"]) if mapping["control_id"] else None,
                    gap_summary=str(analysis["gap_summary"]),
                    severity=analysis["severity"],
                    original_policy_text=draft["original_policy_text"],
                    proposed_policy_text=draft["proposed_policy_text"],
                    owner_task=draft["task"],
                    owner=obligation.responsible_party,
                    confidence=float(confidence),
                )
                findings.append(finding)
            self._obligations.save_many(obligations)
            for finding in findings:
                self._findings.save(finding)
            created_findings += len(findings)
            processed_documents += 1
        return {"documents_processed": processed_documents, "findings_created": created_findings}
