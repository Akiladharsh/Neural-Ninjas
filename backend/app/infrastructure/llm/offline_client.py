import json
import re

from pydantic import BaseModel

from app.services.text import truncate_at_word_boundary


class OfflineLLMClient:
    """Deterministic heuristic extractor for local demos; not a legal interpretation."""

    _obligation_pattern = re.compile(
        r"\b(?:shall|must|required to|is required|are required|needs? to)\b",
        flags=re.IGNORECASE,
    )

    def generate_structured(self, *, prompt: str, response_schema: type[BaseModel]) -> BaseModel:
        marker = "Clauses (JSON):\n"
        _, separator, clause_payload = prompt.rpartition(marker)
        if not separator:
            raise ValueError("Offline extractor could not locate the supplied clauses.")
        try:
            clauses = json.loads(clause_payload)["clauses"]
        except (json.JSONDecodeError, KeyError, TypeError) as error:
            raise ValueError("Offline extractor could not read the supplied clauses.") from error

        obligations: list[dict[str, object]] = []
        for clause in clauses:
            text = clause.get("text")
            reference = clause.get("clause_reference")
            if not isinstance(text, str) or not isinstance(reference, str):
                raise TypeError("Offline extractor received a malformed clause.")
            if not self._obligation_pattern.search(text):
                continue
            obligations.append(
                {
                    "summary": truncate_at_word_boundary(text, 180),
                    "action_required": text,
                    "responsible_party": "Compliance Operations",
                    "deadline": None,
                    "clause_reference": reference,
                    "confidence": 0.55,
                }
            )
        return response_schema.model_validate({"obligations": obligations})
