from pathlib import Path
from typing import TypeVar
from uuid import uuid4

from pydantic import BaseModel, Field

from app.core.constants import MAX_LLM_RETRIES
from app.domain.models.obligation import Citation, Obligation
from app.domain.ports.llm import LLMClient

TModel = TypeVar("TModel", bound=BaseModel)


class ExtractedObligation(BaseModel):
    summary: str
    action_required: str
    responsible_party: str = "Unspecified"
    deadline: str | None = None
    clause_reference: str
    confidence: float = Field(ge=0, le=1)


class ExtractionResponse(BaseModel):
    obligations: list[ExtractedObligation]


class ObligationExtractorAgent:
    def __init__(self, llm_client: LLMClient, prompt_path: Path) -> None:
        self._llm_client = llm_client
        self._prompt_path = prompt_path

    def extract(
        self,
        document_id: str,
        filename: str,
        clauses: list[dict[str, str | int]],
    ) -> list[Obligation]:
        prompt = (
            self._prompt_path.read_text(encoding="utf-8")
            + "\n\nRegulatory document: "
            + filename
            + "\nClauses (JSON):\n"
            + ExtractionInput(clauses=clauses).model_dump_json()
        )
        response = self._generate(prompt)
        clauses_by_reference = {str(item["clause_reference"]): item for item in clauses}
        obligations: list[Obligation] = []
        for item in response.obligations:
            clause = clauses_by_reference.get(item.clause_reference)
            if clause is None:
                raise ValueError(f"Model cited unknown clause {item.clause_reference!r}.")
            obligations.append(
                Obligation(
                    id=str(uuid4()),
                    source_document_id=document_id,
                    summary=item.summary,
                    action_required=item.action_required,
                    responsible_party=item.responsible_party,
                    deadline=item.deadline,
                    citation=Citation(
                        document_name=filename,
                        clause_reference=item.clause_reference,
                        source_text=str(clause["text"]),
                        page_number=int(clause["page_number"]),
                    ),
                    confidence=item.confidence,
                )
            )
        return obligations

    def _generate(self, prompt: str) -> ExtractionResponse:
        last_error: Exception | None = None
        retry_prompt = prompt
        for _ in range(MAX_LLM_RETRIES + 1):
            try:
                result = self._llm_client.generate_structured(
                    prompt=retry_prompt, response_schema=ExtractionResponse
                )
                return ExtractionResponse.model_validate(result.model_dump())
            except (ValueError, TypeError) as error:
                last_error = error
                retry_prompt = f"{prompt}\nPrevious output failed validation: {error}"
        raise ValueError(
            "Obligation extraction failed schema validation after retries."
        ) from last_error


class ExtractionInput(BaseModel):
    clauses: list[dict[str, str | int]]
