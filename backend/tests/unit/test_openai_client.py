from types import SimpleNamespace

import pytest
from pydantic import BaseModel

from app.core.exceptions import LLMConfigurationError
from app.infrastructure.llm import openai_client
from app.infrastructure.llm.openai_client import OpenAIClient


class ExampleResponse(BaseModel):
    answer: str


class FakeResponse:
    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict[str, object]:
        return {"choices": [{"message": {"content": '{"answer":"validated"}'}}]}


def test_openai_client_sends_authenticated_request_and_validates_response(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        openai_client,
        "get_settings",
        lambda: SimpleNamespace(
            openai_api_key="", openai_model="test-model", llm_api_key="test-key"
        ),
    )
    request: dict[str, object] = {}

    def fake_post(url: str, **kwargs: object) -> FakeResponse:
        request["url"] = url
        request.update(kwargs)
        return FakeResponse()

    monkeypatch.setattr(openai_client.httpx, "post", fake_post)

    result = OpenAIClient().generate_structured(
        prompt="Return a response.",
        response_schema=ExampleResponse,
    )

    assert result == ExampleResponse(answer="validated")
    assert request["url"] == "https://api.openai.com/v1/chat/completions"
    assert request["headers"] == {"Authorization": "Bearer test-key"}
    assert request["json"]["model"] == "test-model"  # type: ignore[index]


def test_openai_client_reports_missing_configuration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        openai_client,
        "get_settings",
        lambda: SimpleNamespace(openai_api_key="", openai_model="", llm_api_key=""),
    )

    with pytest.raises(LLMConfigurationError, match="OpenAI is not configured"):
        OpenAIClient().generate_structured(
            prompt="Return a response.",
            response_schema=ExampleResponse,
        )
