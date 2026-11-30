from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Regulatory Compliance Copilot"
    database_url: str = "sqlite:///./compliance.db"
    llm_provider: Literal["azure_openai", "openai", "gemini", "offline"] = "azure_openai"
    llm_api_key: str = ""
    openai_api_key: str = ""
    openai_model: str = ""
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.1-flash-lite"
    llm_rate_limit_retries: int = Field(default=2, ge=0, le=6)
    llm_retry_base_seconds: float = Field(default=1.0, ge=0, le=30)
    azure_openai_endpoint: str = ""
    azure_openai_api_key: str = ""
    azure_openai_deployment: str = ""
    azure_openai_api_version: str = "2024-10-21"
    upload_dir: str = "./app/data/circulars"
    chroma_path: str = "./app/data/chroma"
    max_upload_mb: int = Field(default=20, ge=1, le=100)
    cors_origins: list[str] = ["http://localhost:5173"]
    regulator_feeds: dict[str, str] = Field(default_factory=dict)

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
