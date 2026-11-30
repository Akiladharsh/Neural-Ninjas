import json
from datetime import date
from pathlib import Path

import pytest
from pydantic import BaseModel

from app.agents.obligation_extractor import ObligationExtractorAgent
from app.core.exceptions import LLMServiceError


class FakeLLM:
    def generate_structured(self, *, prompt: str, response_schema: type[BaseModel]) -> BaseModel:
        return response_schema.model_validate(
            {
                "obligations": [
                    {
                        "summary": "Retain review evidence.",
                        "action_required": "Retain review evidence.",
                        "responsible_party": "Operations",
                        "deadline": None,
                        "clause_reference": "2.1",
                        "confidence": 0.9,
                    }
                ]
            }
        )


class RetryFakeLLM:
    def __init__(self) -> None:
        self.calls = 0

    def generate_structured(self, *, prompt: str, response_schema: type[BaseModel]) -> BaseModel:
        self.calls += 1
        reference = "6(1)" if self.calls == 1 else "7(1)"
        return response_schema.model_validate(
            {
                "obligations": [
                    {
                        "summary": "Retain review evidence.",
                        "action_required": "Retain review evidence.",
                        "responsible_party": "Operations",
                        "deadline": None,
                        "clause_reference": reference,
                        "confidence": 0.9,
                    }
                ]
            }
        )


class InvalidReferenceFakeLLM:
    def generate_structured(self, *, prompt: str, response_schema: type[BaseModel]) -> BaseModel:
        return response_schema.model_validate(
            {
                "obligations": [
                    {
                        "summary": "Retain review evidence.",
                        "action_required": "Retain review evidence.",
                        "responsible_party": "Operations",
                        "deadline": None,
                        "clause_reference": "6(1)",
                        "confidence": 0.9,
                    }
                ]
            }
        )


class RetryDeadlineFakeLLM:
    def __init__(self) -> None:
        self.calls = 0

    def generate_structured(self, *, prompt: str, response_schema: type[BaseModel]) -> BaseModel:
        self.calls += 1
        deadline = "Without delay" if self.calls == 1 else "2026-11-30"
        return response_schema.model_validate(
            {
                "obligations": [
                    {
                        "summary": "Submit the report.",
                        "action_required": "Submit the report without delay.",
                        "responsible_party": "Operations",
                        "deadline": deadline,
                        "clause_reference": "2.1",
                        "confidence": 0.9,
                    }
                ]
            }
        )


class BatchFakeLLM:
    def __init__(self) -> None:
        self.calls = 0

    def generate_structured(self, *, prompt: str, response_schema: type[BaseModel]) -> BaseModel:
        self.calls += 1
        clauses_json = prompt.split("Clauses (JSON):\n", maxsplit=1)[1]
        first_clause = json.loads(clauses_json)["clauses"][0]
        reference = str(first_clause["clause_reference"])
        return response_schema.model_validate(
            {
                "obligations": [
                    {
                        "summary": f"Follow requirement {reference}.",
                        "action_required": f"Follow requirement {reference}.",
                        "responsible_party": "Operations",
                        "deadline": None,
                        "clause_reference": reference,
                        "confidence": 0.9,
                    }
                ]
            }
        )


def test_extractor_attaches_exact_source_clause(tmp_path: Path) -> None:
    prompt = tmp_path / "prompt.md"
    prompt.write_text("extract", encoding="utf-8")
    clause_text = "2.1 The entity shall retain review evidence."
    extractor = ObligationExtractorAgent(FakeLLM(), prompt)

    obligations = extractor.extract(
        "document-1",
        "training.pdf",
        [{"clause_reference": "2.1", "page_number": 3, "text": clause_text}],
    )

    assert obligations[0].citation.source_text == clause_text
    assert obligations[0].citation.page_number == 3


def test_extractor_batches_large_documents_and_keeps_citations(
    tmp_path: Path,
) -> None:
    prompt = tmp_path / "prompt.md"
    prompt.write_text("extract", encoding="utf-8")
    llm = BatchFakeLLM()
    extractor = ObligationExtractorAgent(llm, prompt)
    clauses = [
        {
            "clause_reference": f"clause-{index}",
            "page_number": index + 1,
            "text": f"Requirement text {index}.",
        }
        for index in range(41)
    ]

    obligations = extractor.extract("document-1", "large.pdf", clauses)

    assert llm.calls == 3
    assert [item.citation.clause_reference for item in obligations] == [
        "clause-0",
        "clause-20",
        "clause-40",
    ]
    assert [item.citation.source_text for item in obligations] == [
        "Requirement text 0.",
        "Requirement text 20.",
        "Requirement text 40.",
    ]


def test_extractor_retries_unknown_reference_and_uses_valid_clause(
    tmp_path: Path,
) -> None:
    prompt = tmp_path / "prompt.md"
    prompt.write_text("extract", encoding="utf-8")
    llm = RetryFakeLLM()
    extractor = ObligationExtractorAgent(llm, prompt)

    obligations = extractor.extract(
        "document-1",
        "training.pdf",
        [{"clause_reference": "7(1)", "page_number": 3, "text": "7(1) Retain evidence."}],
    )

    assert llm.calls == 2
    assert obligations[0].citation.clause_reference == "7(1)"


def test_extractor_returns_gateway_error_after_invalid_reference_retries(
    tmp_path: Path,
) -> None:
    prompt = tmp_path / "prompt.md"
    prompt.write_text("extract", encoding="utf-8")
    extractor = ObligationExtractorAgent(InvalidReferenceFakeLLM(), prompt)

    with pytest.raises(LLMServiceError, match="did not match the required schema") as error:
        extractor.extract(
            "document-1",
            "training.pdf",
            [{"clause_reference": "7(1)", "page_number": 3, "text": "7(1) Retain evidence."}],
        )

    assert error.value.status_code == 502


def test_extractor_retries_non_calendar_deadline(tmp_path: Path) -> None:
    prompt = tmp_path / "prompt.md"
    prompt.write_text("extract", encoding="utf-8")
    llm = RetryDeadlineFakeLLM()
    extractor = ObligationExtractorAgent(llm, prompt)

    obligations = extractor.extract(
        "document-1",
        "training.pdf",
        [{"clause_reference": "2.1", "page_number": 3, "text": "2.1 Submit without delay."}],
    )

    assert llm.calls == 2
    assert obligations[0].deadline == date(2026, 11, 30)
