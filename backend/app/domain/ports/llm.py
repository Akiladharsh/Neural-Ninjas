from typing import Protocol

from pydantic import BaseModel


class LLMClient(Protocol):
    def generate_structured(self, *, prompt: str, response_schema: type[BaseModel]) -> BaseModel:
        """Return a response validated against the requested schema or raise an error."""
