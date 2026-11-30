import json

import httpx
from pydantic import BaseModel, ValidationError

from app.core.config import get_settings
from app.core.exceptions import LLMConfigurationError


class AzureOpenAIClient:
    def generate_structured(self, *, prompt: str, response_schema: type[BaseModel]) -> BaseModel:
        settings = get_settings()
        api_key = settings.azure_openai_api_key or settings.llm_api_key
        if not all(
            (
                settings.azure_openai_endpoint,
                api_key,
                settings.azure_openai_deployment,
            )
        ):
            raise LLMConfigurationError(
                "Azure OpenAI is not configured. Set its endpoint, key, and deployment in .env."
            )
        endpoint = settings.azure_openai_endpoint.rstrip("/")
        url = (
            f"{endpoint}/openai/deployments/{settings.azure_openai_deployment}/chat/completions"
            f"?api-version={settings.azure_openai_api_version}"
        )
        response = httpx.post(
            url,
            headers={"api-key": api_key},
            json={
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
        content = response.json()["choices"][0]["message"]["content"]
        try:
            return response_schema.model_validate(json.loads(content))
        except (json.JSONDecodeError, ValidationError, KeyError, IndexError) as error:
            raise ValueError(
                "Azure OpenAI returned a response that does not match the schema."
            ) from error
