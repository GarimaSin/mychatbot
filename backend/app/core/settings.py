from functools import lru_cache
from typing import Any
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    environment: str = "development"
    app_name: str = "SupportPilot AI"
    default_org_id: str = "00000000-0000-0000-0000-000000000001"

    database_url: str = "postgresql://support:support@postgres:5432/support_ai"
    redis_url: str = "redis://redis:6379/0"
    db_pool_size: int = 20

    openai_api_key: str = Field(default="", repr=False)
    openai_chat_model: str = "gpt-4.1-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int = 1536
    openai_timeout_seconds: int = 45

    admin_api_key: str = Field(default="change-me-admin-key", repr=False)
    cors_origins: list[str] = ["http://localhost:3000"]

    max_upload_mb: int = 20
    chunk_size: int = 900
    chunk_overlap: int = 150
    retrieve_top_k: int = 8
    similarity_min: float = 0.18
    rate_limit_per_minute: int = 60

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: Any) -> list[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
