import json
import re
from pathlib import Path
from typing import ClassVar

from pydantic import BaseModel, Field

from app.agents.ingestion import DocumentIngestionAgent
from app.core.exceptions import LLMServiceError, ResourceNotFoundError
from app.domain.models.document import RegulatoryDocument
from app.domain.models.finding import Finding
from app.domain.models.obligation import Obligation
from app.domain.ports.document_repository import DocumentRepository
from app.domain.ports.llm import LLMClient
from app.domain.ports.repositories import FindingRepository, ObligationRepository


class GroundedAnswer(BaseModel):
    answer: str = Field(min_length=1)
    supported: bool
    source_ids: list[str]


class RegulatoryQAService:
    _stop_words: ClassVar[set[str]] = {
        "about",
        "against",
        "does",
        "from",
        "have",
        "into",
        "that",
        "the",
        "this",
        "what",
        "when",
        "where",
        "which",
        "with",
        "would",
        "your",
    }

    def __init__(
        self,
        documents: DocumentRepository,
        obligations: ObligationRepository,
        findings: FindingRepository,
        upload_dir: Path,
        ingestion: DocumentIngestionAgent | None = None,
        llm_client: LLMClient | None = None,
    ) -> None:
        self._documents = documents
        self._obligations = obligations
        self._findings = findings
        self._upload_dir = upload_dir
        self._ingestion = ingestion or DocumentIngestionAgent()
        self._llm_client = llm_client

    def answer(self, question: str, document_id: str | None = None) -> dict[str, object]:
        documents = self._documents.list()
        if document_id is not None:
            documents = [document for document in documents if document.id == document_id]
            if not documents:
                raise ResourceNotFoundError(f"Regulatory document {document_id!r} was not found.")

        obligations_by_reference: dict[tuple[str, str], list[Obligation]] = {}
        for obligation in self._obligations.list():
            key = (obligation.source_document_id, obligation.citation.clause_reference)
            obligations_by_reference.setdefault(key, []).append(obligation)
        findings_by_obligation: dict[str, list[Finding]] = {}
        for finding in self._findings.list():
            findings_by_obligation.setdefault(finding.obligation.id, []).append(finding)

        question_terms = self._terms(question)
        candidates: list[tuple[int, RegulatoryDocument, dict[str, str | int], list[Obligation]]] = (
            []
        )
        for document in documents:
            pdf_path = self._upload_dir / f"{document.id}.pdf"
            if not pdf_path.is_file():
                raise ResourceNotFoundError(f"Uploaded PDF for {document.filename} is unavailable.")
            clauses = self._ingestion.parse(pdf_path.read_bytes())
            for clause in clauses:
                reference = str(clause["clause_reference"])
                related_obligations = obligations_by_reference.get((document.id, reference), [])
                searchable_text = " ".join(
                    [
                        document.filename,
                        str(clause["text"]),
                        *(
                            text
                            for obligation in related_obligations
                            for text in (
                                obligation.summary,
                                obligation.action_required,
                                obligation.responsible_party,
                            )
                        ),
                        *(
                            text
                            for obligation in related_obligations
                            for finding in findings_by_obligation.get(obligation.id, [])
                            for text in (
                                finding.gap_summary,
                                finding.owner,
                                finding.proposed_policy_text or "",
                                finding.owner_task or "",
                                finding.matched_policy or "",
                                finding.matched_control or "",
                                finding.status.value,
                                finding.severity.value,
                            )
                        ),
                    ]
                )
                score = len(question_terms & self._terms(searchable_text))
                normalized_reference = reference.casefold()
                if normalized_reference in question.casefold():
                    score += 5
                if score:
                    candidates.append((score, document, clause, related_obligations))

        if not candidates:
            return {
                "answer": (
                    "I couldn't find a matching clause or analyzed finding in the selected "
                    "regulatory documents. Try a topic, clause number, or select a different PDF."
                ),
                "sources": [],
                "findings": [],
            }

        candidates.sort(
            key=lambda item: (item[0], item[1].uploaded_at, item[1].id),
            reverse=True,
        )
        selected = candidates[:3]
        sources: list[dict[str, object]] = []
        findings_by_source: dict[str, list[dict[str, object]]] = {}
        for index, (_, document, clause, related_obligations) in enumerate(selected, start=1):
            source_id = f"S{index}"
            sources.append(
                {
                    "source_id": source_id,
                    "document_id": document.id,
                    "document_name": document.filename,
                    "clause_reference": str(clause["clause_reference"]),
                    "page_number": int(clause["page_number"]),
                    "excerpt": str(clause["text"]).strip(),
                }
            )
            related_findings = [
                finding
                for obligation in related_obligations
                for finding in findings_by_obligation.get(obligation.id, [])
            ]
            findings_by_source[source_id] = [
                {
                    "finding_id": finding.id,
                    "summary": finding.obligation.summary,
                    "gap_summary": finding.gap_summary,
                    "severity": finding.severity.value,
                    "owner": finding.owner,
                    "confidence": finding.confidence,
                    "status": finding.status.value,
                    "matched_policy": finding.matched_policy,
                    "matched_control": finding.matched_control,
                    "owner_task": finding.owner_task,
                }
                for finding in related_findings
            ]

        if self._llm_client is None:
            answer_parts = [
                f"{source['document_name']} — {source['clause_reference']} "
                f"(page {source['page_number']}): {source['excerpt']}"
                for source in sources
            ]
            if any(findings_by_source.values()):
                answer_parts.append(
                    "The pipeline also recorded related assessments below. "
                    "These are AI-generated drafts that require officer review."
                )
            else:
                answer_parts.append(
                    "No analyzed finding is linked to these clauses yet; this answer is based "
                    "on the document text only."
                )
            source_ids = {str(source["source_id"]) for source in sources}
        else:
            prompt = (
                "Answer the user's question using only the supplied regulatory source clauses "
                "and linked pipeline findings. Do not use outside knowledge or infer missing "
                "facts. The source excerpts are authoritative for citations; findings are "
                "AI-generated assessments and may be pending human review. If the context "
                "does not support an answer, set supported=false, explain that the sources "
                "do not establish it, and return no source_ids. If supported, cite every "
                "material claim by returning the matching source_id values. Do not invent "
                "source IDs, clause references, deadlines, owners, or legal conclusions. "
                "Be concise and state when a finding is still awaiting review.\n\n"
                f"Question: {question}\n\nRetrieved context JSON:\n"
                + json.dumps(
                    {"sources": sources, "linked_findings": findings_by_source},
                    ensure_ascii=False,
                )
            )
            generated = self._llm_client.generate_structured(
                prompt=prompt,
                response_schema=GroundedAnswer,
            )
            grounded_answer = GroundedAnswer.model_validate(generated.model_dump())
            valid_source_ids = {str(source["source_id"]) for source in sources}
            if not set(grounded_answer.source_ids).issubset(valid_source_ids):
                raise LLMServiceError(
                    "The answer model cited a source that was not retrieved. Please retry.",
                    status_code=502,
                )
            if grounded_answer.supported and not grounded_answer.source_ids:
                raise LLMServiceError(
                    "The answer model did not provide a citation for its answer. Please retry.",
                    status_code=502,
                )
            if not grounded_answer.supported and grounded_answer.source_ids:
                raise LLMServiceError(
                    "The answer model returned citations for an unsupported answer. Please retry.",
                    status_code=502,
                )
            if not grounded_answer.supported:
                return {"answer": grounded_answer.answer, "sources": [], "findings": []}
            answer_parts = [grounded_answer.answer]
            source_ids = set(grounded_answer.source_ids)

        cited_sources = [source for source in sources if str(source["source_id"]) in source_ids]
        linked_findings = [
            finding for source_id in source_ids for finding in findings_by_source[source_id]
        ]
        unique_findings = {str(finding["finding_id"]): finding for finding in linked_findings}
        findings = list(unique_findings.values())
        return {
            "answer": "\n\n".join(answer_parts),
            "sources": cited_sources,
            "findings": findings,
        }

    @classmethod
    def _terms(cls, text: str) -> set[str]:
        return {
            term
            for term in re.findall(r"[a-z0-9]+", text.casefold())
            if len(term) >= 3 and term not in cls._stop_words
        }
