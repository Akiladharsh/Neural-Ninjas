from types import SimpleNamespace

import pytest
from pydantic import BaseModel

from app.core.exceptions import LLMConfigurationError
from app.infrastructure.llm import azure_openai_client
from app.infrastructure.llm.azure_openai_client import AzureOpenAIClient


class ExampleResponse(BaseModel):
    answer: str


class FakeResponse:
    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict[str, object]:
        return {"choices": [{"message": {"content": '{"answer":"validated"}'}}]}


def test_azure_client_uses_generic_api_key_fallback_and_validates_response(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        azure_openai_client,
        "get_settings",
        lambda: SimpleNamespace(
            azure_openai_endpoint="https://example.openai.azure.com",
            azure_openai_api_key="",
            azure_openai_deployment="demo",
            azure_openai_api_version="2024-10-21",
            llm_api_key="test-key",
        ),
    )
    request: dict[str, object] = {}

    def fake_post(url: str, **kwargs: object) -> FakeResponse:
        request["url"] = url
        request.update(kwargs)
        return FakeResponse()

    monkeypatch.setattr(azure_openai_client.httpx, "post", fake_post)

    result = AzureOpenAIClient().generate_structured(
        prompt="Return a response.",
        response_schema=ExampleResponse,
    )

    assert result == ExampleResponse(answer="validated")
    assert request["headers"] == {"api-key": "test-key"}


def test_azure_client_reports_missing_configuration(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        azure_openai_client,
        "get_settings",
        lambda: SimpleNamespace(
            azure_openai_endpoint="",
            azure_openai_api_key="",
            azure_openai_deployment="",
            llm_api_key="",
        ),
    )

    with pytest.raises(LLMConfigurationError, match="Azure OpenAI is not configured"):
        AzureOpenAIClient().generate_structured(
            prompt="Return a response.",
            response_schema=ExampleResponse,
        )
