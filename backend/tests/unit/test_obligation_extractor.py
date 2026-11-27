from pathlib import Path

from pydantic import BaseModel

from app.agents.obligation_extractor import ObligationExtractorAgent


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
