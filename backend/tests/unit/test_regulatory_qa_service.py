from pathlib import Path

import pymupdf
import pytest
from pydantic import BaseModel

from app.application.regulatory_qa_service import RegulatoryQAService
from app.core.exceptions import LLMServiceError, ResourceNotFoundError
from app.domain.enums import FindingStatus, Severity
from app.domain.models.document import RegulatoryDocument
from app.domain.models.finding import Finding
from app.domain.models.obligation import Citation, Obligation
from app.domain.ports.llm import LLMClient


class FakeDocuments:
    def __init__(self, documents: list[RegulatoryDocument]) -> None:
        self.documents = documents

    def list(self) -> list[RegulatoryDocument]:
        return self.documents


class FakeObligations:
    def __init__(self, obligations: list[Obligation]) -> None:
        self.obligations = obligations

    def list(self) -> list[Obligation]:
        return self.obligations

    def save_many(self, _: object) -> None:
        return


class FakeFindings:
    def __init__(self, findings: list[Finding]) -> None:
        self.findings = findings

    def list(self, status: str | None = None, severity: str | None = None) -> list[Finding]:
        del status, severity
        return self.findings

    def get(self, _: str) -> Finding | None:
        return None

    def save(self, _: Finding) -> None:
        return


def create_pdf(path: Path, text: str) -> None:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), text)
    document.save(path)
    document.close()


def make_service(
    tmp_path: Path,
    obligations: list[Obligation] | None = None,
    findings: list[Finding] | None = None,
    llm_client: LLMClient | None = None,
) -> RegulatoryQAService:
    document = RegulatoryDocument(
        id="doc-1",
        filename="sample-circular.pdf",
        content_hash="hash",
    )
    create_pdf(tmp_path / "doc-1.pdf", "1. Customer data must be retained for seven years.")
    return RegulatoryQAService(
        FakeDocuments([document]),
        FakeObligations(obligations or []),
        FakeFindings(findings or []),
        tmp_path,
        llm_client=llm_client,
    )


def test_regulatory_qa_answers_from_uploaded_unprocessed_pdf(tmp_path: Path) -> None:
    service = make_service(tmp_path)

    result = service.answer("What does the circular say about customer data retention?")

    assert "Customer data must be retained for seven years" in result["answer"]
    assert result["sources"][0]["document_name"] == "sample-circular.pdf"
    assert result["sources"][0]["clause_reference"] == "1"
    assert result["findings"] == []
    assert "No analyzed finding" in result["answer"]


def test_regulatory_qa_includes_linked_finding_assessment(tmp_path: Path) -> None:
    obligation = Obligation(
        id="obligation-1",
        source_document_id="doc-1",
        summary="Retain customer data for seven years",
        action_required="Define and evidence the retention schedule",
        responsible_party="Data Office",
        citation=Citation(
            document_name="sample-circular.pdf",
            clause_reference="1",
            source_text="1. Customer data must be retained for seven years.",
            page_number=1,
        ),
        confidence=0.8,
    )
    finding = Finding(
        id="finding-1",
        obligation=obligation,
        gap_summary="Retention schedule is not documented.",
        severity=Severity.HIGH,
        owner="Data Office",
        confidence=0.75,
        status=FindingStatus.PENDING_REVIEW,
        matched_policy="4",
        matched_control="CTRL-PRIVACY-01",
        owner_task="Document retention schedule",
    )
    service = make_service(tmp_path, [obligation], [finding])

    result = service.answer("What finding did the review make about retention?")

    assert result["findings"][0]["finding_id"] == "finding-1"
    assert result["findings"][0]["severity"] == Severity.HIGH
    assert result["findings"][0]["status"] == FindingStatus.PENDING_REVIEW.value
    assert result["findings"][0]["owner_task"] == "Document retention schedule"


def test_regulatory_qa_refuses_to_answer_without_a_source_match(tmp_path: Path) -> None:
    service = make_service(tmp_path)

    result = service.answer("What is the bank's office address?")

    assert result["sources"] == []
    assert result["findings"] == []
    assert "couldn't find a matching" in result["answer"]


def test_regulatory_qa_rejects_unknown_document_filter(tmp_path: Path) -> None:
    service = make_service(tmp_path)

    with pytest.raises(ResourceNotFoundError, match="was not found"):
        service.answer("retention", document_id="missing")


class FakeGroundedLLM:
    def __init__(self, source_ids: list[str], supported: bool = True) -> None:
        self.source_ids = source_ids
        self.supported = supported
        self.prompt = ""

    def generate_structured(self, *, prompt: str, response_schema: type[BaseModel]) -> BaseModel:
        self.prompt = prompt
        answer = {
            "answer": "The retrieved source says records must be retained.",
            "supported": self.supported,
            "source_ids": self.source_ids,
        }
        return response_schema.model_validate(answer)


def test_regulatory_qa_uses_llm_with_retrieved_context_and_returns_cited_sources(
    tmp_path: Path,
) -> None:
    llm_client = FakeGroundedLLM(["S1"])
    service = make_service(tmp_path, llm_client=llm_client)

    result = service.answer("What does the circular say about customer data?")

    assert "Retrieved context JSON" in llm_client.prompt
    assert "customer data must be retained" in llm_client.prompt.casefold()
    assert result["answer"] == "The retrieved source says records must be retained."
    assert result["sources"][0]["source_id"] == "S1"


def test_regulatory_qa_rejects_llm_citations_outside_retrieved_context(
    tmp_path: Path,
) -> None:
    service = make_service(tmp_path, llm_client=FakeGroundedLLM(["S99"]))

    with pytest.raises(LLMServiceError, match="not retrieved"):
        service.answer("What does the circular say about customer data?")


def test_regulatory_qa_returns_llm_refusal_without_citations(tmp_path: Path) -> None:
    service = make_service(
        tmp_path,
        llm_client=FakeGroundedLLM([], supported=False),
    )

    result = service.answer("What does the circular say about customer data?")

    assert result["sources"] == []
    assert result["findings"] == []
