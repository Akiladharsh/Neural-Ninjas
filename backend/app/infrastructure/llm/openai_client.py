import json

import httpx
from pydantic import BaseModel, ValidationError

from app.core.config import get_settings
from app.core.exceptions import LLMConfigurationError


class OpenAIClient:
    def generate_structured(self, *, prompt: str, response_schema: type[BaseModel]) -> BaseModel:
        settings = get_settings()
        api_key = settings.openai_api_key or settings.llm_api_key
        if not api_key or not settings.openai_model:
            raise LLMConfigurationError(
                "OpenAI is not configured. Set OPENAI_API_KEY and OPENAI_MODEL in .env."
            )
        response = httpx.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": settings.openai_model,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            f"{prompt}\n\nRequired JSON schema:\n"
                            f"{json.dumps(response_schema.model_json_schema())}"
                        ),
                    },
                    {"role": "user", "content": "Return the requested structured response."},
                ],
                "response_format": {"type": "json_object"},
                "temperature": 0,
            },
            timeout=60,
        )
        response.raise_for_status()
        try:
            content = response.json()["choices"][0]["message"]["content"]
            return response_schema.model_validate(json.loads(content))
        except (json.JSONDecodeError, ValidationError, KeyError, IndexError, TypeError) as error:
            raise ValueError(
                "OpenAI returned a response that does not match the schema."
            ) from error
