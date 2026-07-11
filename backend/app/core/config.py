from functools import lru_cache
from typing import Annotated, Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "FixRecall AI API"
    database_url: str = "sqlite+pysqlite:///./fixrecall.db"
    cors_allowed_origins: Annotated[list[str], NoDecode] = ["http://localhost:3000"]
    demo_user_id: str = "00000000-0000-4000-8000-000000000001"
    embedding_provider: Literal["local", "bedrock"] = "local"
    aws_region: str = "us-east-1"
    bedrock_embedding_model_id: str = "amazon.titan-embed-text-v1"
    reasoning_provider: Literal["local", "bedrock"] = "local"
    bedrock_reasoning_model_id: str = ""

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_database_url(cls, value: object) -> object:
        if not isinstance(value, str):
            return value
        if value.startswith("cockroachdb://"):
            value = value.replace("cockroachdb://", "cockroachdb+psycopg://", 1)
        return value

    @field_validator("cors_allowed_origins", mode="before")
    @classmethod
    def parse_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
