import json

import httpx
from pydantic import BaseModel, ValidationError

from app.core.config import get_settings
from app.core.exceptions import LLMConfigurationError, LLMServiceError


class GeminiClient:
    def generate_structured(self, *, prompt: str, response_schema: type[BaseModel]) -> BaseModel:
        settings = get_settings()
        if not settings.gemini_api_key or not settings.gemini_model:
            raise LLMConfigurationError(
                "Gemini is not configured. Set GEMINI_API_KEY and GEMINI_MODEL in .env."
            )
        schema_prompt = (
            f"{prompt}\n\nRequired JSON schema:\n"
            f"{json.dumps(response_schema.model_json_schema())}"
        )
        try:
            response = httpx.post(
                (
                    "https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{settings.gemini_model}:generateContent"
                ),
                headers={"x-goog-api-key": settings.gemini_api_key},
                json={
                    "systemInstruction": {"parts": [{"text": schema_prompt}]},
                    "contents": [
                        {
                            "role": "user",
                            "parts": [{"text": "Return the requested structured response."}],
                        }
                    ],
                    "generationConfig": {
                        "responseMimeType": "application/json",
                        "temperature": 0,
                    },
                },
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
            if status_code == 429 or status_code >= 500:
                raise LLMServiceError(
                    "Gemini is temporarily unavailable or rate-limited. Please try again."
                ) from error
            raise LLMServiceError(
                f"Gemini rejected the request with HTTP {status_code}. "
                "Check the configured model and API key access.",
                status_code=502,
            ) from error

        try:
            content = response.json()["candidates"][0]["content"]["parts"][0]["text"]
            return response_schema.model_validate(json.loads(content))
        except (json.JSONDecodeError, ValidationError, KeyError, IndexError, TypeError) as error:
            raise ValueError("Gemini returned a response that does not match the schema.") from error
