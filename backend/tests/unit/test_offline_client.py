import json

from app.agents.obligation_extractor import ExtractionResponse
from app.infrastructure.llm.offline_client import OfflineLLMClient


def test_offline_client_extracts_only_normative_clauses_with_exact_references() -> None:
    prompt = "Extract obligations.\nClauses (JSON):\n" + json.dumps(
        {
            "clauses": [
                {
                    "clause_reference": "Direction 1 (p. 1)",
                    "page_number": 1,
                    "text": "The regulated entity must retain records.",
                },
                {
                    "clause_reference": "Direction 2 (p. 1)",
                    "page_number": 1,
                    "text": "This direction applies to all entities.",
                },
            ]
        }
    )

    result = OfflineLLMClient().generate_structured(
        prompt=prompt,
        response_schema=ExtractionResponse,
    )

    assert isinstance(result, ExtractionResponse)
    assert len(result.obligations) == 1
    assert result.obligations[0].clause_reference == "Direction 1 (p. 1)"
    assert result.obligations[0].action_required == "The regulated entity must retain records."
    assert result.obligations[0].confidence == 0.55
