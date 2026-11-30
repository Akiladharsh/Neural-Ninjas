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
    def __init__(
        self,
        status_code: int,
        upstream_status: str = "UNAVAILABLE",
        message: str = "upstream unavailable",
    ) -> None:
        self.request = httpx.Request("POST", "https://example.test")
        self.response = httpx.Response(
            status_code,
            json={"error": {"status": upstream_status, "message": message}},
            request=self.request,
        )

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
        lambda: SimpleNamespace(
            gemini_api_key="test-key",
            gemini_model="test-model",
            llm_api_key="",
            llm_rate_limit_retries=0,
            llm_retry_base_seconds=0,
        ),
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
    assert request["json"]["generationConfig"]["responseJsonSchema"] == (  # type: ignore[index]
        ExampleResponse.model_json_schema()
    )
    assert request["json"]["contents"][0]["parts"][0]["text"] == "Return a response."  # type: ignore[index]


def test_gemini_client_reports_missing_configuration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        gemini_client,
        "get_settings",
        lambda: SimpleNamespace(
            gemini_api_key="",
            gemini_model="gemini-2.5-flash",
            llm_api_key="",
            llm_rate_limit_retries=0,
            llm_retry_base_seconds=0,
        ),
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
        lambda: SimpleNamespace(
            gemini_api_key="test-key",
            gemini_model="test-model",
            llm_api_key="",
            llm_rate_limit_retries=0,
            llm_retry_base_seconds=0,
        ),
    )

    monkeypatch.setattr(gemini_client.httpx, "post", lambda *args, **kwargs: FakeErrorResponse(503))

    with pytest.raises(LLMServiceError, match="HTTP 503: UNAVAILABLE") as error:
        GeminiClient().generate_structured(
            prompt="Return a response.",
            response_schema=ExampleResponse,
        )

    assert error.value.status_code == 503


def test_gemini_client_reports_quota_limit_separately(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        gemini_client,
        "get_settings",
        lambda: SimpleNamespace(
            gemini_api_key="test-key",
            gemini_model="test-model",
            llm_api_key="",
            llm_rate_limit_retries=2,
            llm_retry_base_seconds=0,
        ),
    )
    monkeypatch.setattr(
        gemini_client.httpx,
        "post",
        lambda *args, **kwargs: FakeErrorResponse(
            429,
            "RESOURCE_EXHAUSTED",
            "insufficient_quota: no credits remain",
        ),
    )

    with pytest.raises(LLMServiceError, match="quota") as error:
        GeminiClient().generate_structured(
            prompt="Return a response.",
            response_schema=ExampleResponse,
        )

    assert error.value.status_code == 429


def test_gemini_client_maps_timeout_to_gateway_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        gemini_client,
        "get_settings",
        lambda: SimpleNamespace(
            gemini_api_key="test-key",
            gemini_model="test-model",
            llm_api_key="",
            llm_rate_limit_retries=0,
            llm_retry_base_seconds=0,
        ),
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


def test_gemini_client_retries_transient_server_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        gemini_client,
        "get_settings",
        lambda: SimpleNamespace(
            gemini_api_key="test-key",
            gemini_model="test-model",
            llm_api_key="",
            llm_rate_limit_retries=1,
            llm_retry_base_seconds=0,
        ),
    )
    responses = iter([FakeErrorResponse(503), FakeResponse()])
    calls = 0

    def fake_post(*args: object, **kwargs: object) -> FakeResponse | FakeErrorResponse:
        nonlocal calls
        calls += 1
        return next(responses)

    monkeypatch.setattr(gemini_client.httpx, "post", fake_post)

    result = GeminiClient().generate_structured(
        prompt="Return a response.",
        response_schema=ExampleResponse,
    )

    assert result == ExampleResponse(answer="validated")
    assert calls == 2


def test_gemini_client_retries_transient_rate_limits(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        gemini_client,
        "get_settings",
        lambda: SimpleNamespace(
            gemini_api_key="test-key",
            gemini_model="test-model",
            llm_api_key="",
            llm_rate_limit_retries=1,
            llm_retry_base_seconds=0,
        ),
    )
    responses = iter([FakeErrorResponse(429, "RESOURCE_EXHAUSTED"), FakeResponse()])
    calls = 0

    def fake_post(*args: object, **kwargs: object) -> FakeResponse | FakeErrorResponse:
        nonlocal calls
        calls += 1
        return next(responses)

    monkeypatch.setattr(gemini_client.httpx, "post", fake_post)

    result = GeminiClient().generate_structured(
        prompt="Return a response.",
        response_schema=ExampleResponse,
    )

    assert result == ExampleResponse(answer="validated")
    assert calls == 2
