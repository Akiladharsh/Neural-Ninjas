from types import SimpleNamespace

import httpx
import pytest
from pydantic import BaseModel

from app.core.exceptions import LLMConfigurationError, LLMServiceError
from app.infrastructure.llm import gemini_client
from app.infrastructure.llm.gemini_client import GeminiClient


class ExampleResponse(BaseModel):
    answer: str


class FakeResponse:
    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict[str, object]:
        return {"candidates": [{"content": {"parts": [{"text": '{"answer":"validated"}'}]}}]}


class FakeErrorResponse:
    def __init__(self, status_code: int) -> None:
        self.request = httpx.Request("POST", "https://example.test")
        self.response = httpx.Response(status_code, request=self.request)

    def raise_for_status(self) -> None:
        raise httpx.HTTPStatusError(
            "upstream unavailable", request=self.request, response=self.response
        )


def test_gemini_client_sends_authenticated_request_and_validates_response(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        gemini_client,
        "get_settings",
        lambda: SimpleNamespace(gemini_api_key="test-key", gemini_model="test-model"),
    )
    request: dict[str, object] = {}

    def fake_post(url: str, **kwargs: object) -> FakeResponse:
        request["url"] = url
        request.update(kwargs)
        return FakeResponse()

    monkeypatch.setattr(gemini_client.httpx, "post", fake_post)

    result = GeminiClient().generate_structured(
        prompt="Return a response.",
        response_schema=ExampleResponse,
    )

    assert result == ExampleResponse(answer="validated")
    assert request["url"] == (
        "https://generativelanguage.googleapis.com/v1beta/models/test-model:generateContent"
    )
    assert request["headers"] == {"x-goog-api-key": "test-key"}
    assert request["json"]["generationConfig"]["responseMimeType"] == "application/json"  # type: ignore[index]


def test_gemini_client_reports_missing_configuration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        gemini_client,
        "get_settings",
        lambda: SimpleNamespace(gemini_api_key="", gemini_model="gemini-2.5-flash"),
    )

    with pytest.raises(LLMConfigurationError, match="Gemini is not configured"):
        GeminiClient().generate_structured(
            prompt="Return a response.",
            response_schema=ExampleResponse,
        )


def test_gemini_client_maps_upstream_unavailable_response(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        gemini_client,
        "get_settings",
        lambda: SimpleNamespace(gemini_api_key="test-key", gemini_model="test-model"),
    )

    monkeypatch.setattr(
        gemini_client.httpx, "post", lambda *args, **kwargs: FakeErrorResponse(503)
    )

    with pytest.raises(LLMServiceError, match="temporarily unavailable") as error:
        GeminiClient().generate_structured(
            prompt="Return a response.",
            response_schema=ExampleResponse,
        )

    assert error.value.status_code == 503


def test_gemini_client_maps_timeout_to_gateway_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        gemini_client,
        "get_settings",
        lambda: SimpleNamespace(gemini_api_key="test-key", gemini_model="test-model"),
    )
    def fake_post(*args: object, **kwargs: object) -> FakeResponse:
        raise httpx.ReadTimeout("timed out")

    monkeypatch.setattr(gemini_client.httpx, "post", fake_post)

    with pytest.raises(LLMServiceError, match="timed out") as error:
        GeminiClient().generate_structured(
            prompt="Return a response.",
            response_schema=ExampleResponse,
        )

    assert error.value.status_code == 504
