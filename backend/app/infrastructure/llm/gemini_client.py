import json
import logging
import time

import httpx
from pydantic import BaseModel, ValidationError

from app.core.config import get_settings
from app.core.exceptions import LLMConfigurationError, LLMServiceError

logger = logging.getLogger(__name__)


class GeminiClient:
    def generate_structured(self, *, prompt: str, response_schema: type[BaseModel]) -> BaseModel:
        settings = get_settings()
        api_key = settings.gemini_api_key or settings.llm_api_key
        if not api_key or not settings.gemini_model:
            raise LLMConfigurationError(
                "Gemini is not configured. Set GEMINI_API_KEY and GEMINI_MODEL in .env."
            )
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{settings.gemini_model}:generateContent"
        )
        request_payload = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseJsonSchema": response_schema.model_json_schema(),
                "temperature": 0,
            },
        }
        for attempt in range(settings.llm_rate_limit_retries + 1):
            try:
                response = httpx.post(
                    url,
                    headers={"x-goog-api-key": api_key},
                    json=request_payload,
                    timeout=60,
                )
            except httpx.TimeoutException as error:
                raise LLMServiceError(
                    "Gemini API request timed out. Please try again.", status_code=504
                ) from error
            except httpx.RequestError as error:
                raise LLMServiceError(
                    "Could not connect to the Gemini API. Please try again."
                ) from error

            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as error:
                status_code = error.response.status_code
                upstream_error: dict[str, object] = {}
                try:
                    payload = error.response.json()
                    if isinstance(payload, dict) and isinstance(payload.get("error"), dict):
                        upstream_error = payload["error"]
                except ValueError:
                    pass
                upstream_status = upstream_error.get("status")
                upstream_message = upstream_error.get("message", "")
                detail = " ".join(
                    value for value in (upstream_status, upstream_message) if isinstance(value, str)
                )
                normalized_detail = detail.casefold()
                quota_exhausted = (
                    "insufficient_quota" in normalized_detail
                    or "no credits" in normalized_detail
                    or ("quota" in normalized_detail and "exceed" in normalized_detail)
                )
                if status_code == 429 and quota_exhausted:
                    raise LLMServiceError(
                        f"Gemini quota is exhausted (HTTP 429: {detail}). "
                        "Check the Google AI Studio project quota before retrying.",
                        status_code=429,
                    ) from error

                retryable = status_code == 429 or status_code >= 500
                if retryable and attempt < settings.llm_rate_limit_retries:
                    delay = settings.llm_retry_base_seconds * (2**attempt)
                    logger.warning(
                        "Gemini returned HTTP %s; retrying request in %.1f seconds "
                        "(attempt %s/%s).",
                        status_code,
                        delay,
                        attempt + 1,
                        settings.llm_rate_limit_retries,
                    )
                    time.sleep(delay)
                    continue
                if status_code == 429:
                    raise LLMServiceError(
                        f"Gemini rate limit reached (HTTP 429{': ' + detail if detail else ''}). "
                        "Check the Google AI Studio quota and retry later.",
                        status_code=429,
                    ) from error
                if status_code >= 500:
                    raise LLMServiceError(
                        f"Gemini is temporarily unavailable (HTTP {status_code}"
                        f"{': ' + detail if detail else ''}). Wait briefly and retry.",
                        status_code=503,
                    ) from error
                raise LLMServiceError(
                    f"Gemini rejected the request with HTTP {status_code}. "
                    "Check the configured model and API key access.",
                    status_code=502,
                ) from error
            break
        else:
            raise LLMServiceError("Gemini request retries were exhausted.", status_code=503)

        try:
            content = response.json()["candidates"][0]["content"]["parts"][0]["text"]
            return response_schema.model_validate(json.loads(content))
        except (json.JSONDecodeError, ValidationError, KeyError, IndexError, TypeError) as error:
            raise ValueError(
                "Gemini returned a response that does not match the schema."
            ) from error
