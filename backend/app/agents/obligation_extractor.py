from datetime import date
from pathlib import Path
from typing import TypeVar
from uuid import uuid4

from pydantic import BaseModel, Field

from app.core.constants import MAX_EXTRACTION_CLAUSES, MAX_LLM_RETRIES
from app.core.exceptions import LLMServiceError
from app.domain.models.obligation import Citation, Obligation
from app.domain.ports.llm import LLMClient

TModel = TypeVar("TModel", bound=BaseModel)


class ExtractedObligation(BaseModel):
    summary: str
    action_required: str
    responsible_party: str = "Unspecified"
    deadline: date | None = None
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
        obligations: list[Obligation] = []
        prompt_template = self._prompt_path.read_text(encoding="utf-8")
        for start in range(0, len(clauses), MAX_EXTRACTION_CLAUSES):
            batch = clauses[start : start + MAX_EXTRACTION_CLAUSES]
            clauses_by_reference = {str(item["clause_reference"]): item for item in batch}
            prompt = (
                prompt_template
                + "\n\nRegulatory document: "
                + filename
                + "\nClauses (JSON):\n"
                + ExtractionInput(clauses=batch).model_dump_json()
            )
            response = self._generate(prompt, set(clauses_by_reference))
            for item in response.obligations:
                clause = clauses_by_reference.get(item.clause_reference)
                if clause is None:
                    raise LLMServiceError(
                        f"The extracted obligation references unknown clause "
                        f"{item.clause_reference!r}."
                    )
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

    def _generate(self, prompt: str, valid_clause_references: set[str]) -> ExtractionResponse:
        last_error: Exception | None = None
        retry_prompt = prompt
        for _ in range(MAX_LLM_RETRIES + 1):
            try:
                result = self._llm_client.generate_structured(
                    prompt=retry_prompt, response_schema=ExtractionResponse
                )
                response = ExtractionResponse.model_validate(result.model_dump())
                unknown_references = sorted(
                    {
                        item.clause_reference
                        for item in response.obligations
                        if item.clause_reference not in valid_clause_references
                    }
                )
                if unknown_references:
                    allowed_references = ", ".join(sorted(valid_clause_references))
                    raise ValueError(
                        f"Unknown clause references: {', '.join(unknown_references)}. "
                        f"Use only exact references from the supplied clauses: "
                        f"{allowed_references}."
                    )
                return response
            except (ValueError, TypeError) as error:
                last_error = error
                retry_prompt = f"{prompt}\nPrevious output failed validation: {error}"
        raise LLMServiceError(
            "The language model returned output that did not match the required schema "
            "or source clauses after retries.",
            status_code=502,
        ) from last_error


class ExtractionInput(BaseModel):
    clauses: list[dict[str, str | int]]
