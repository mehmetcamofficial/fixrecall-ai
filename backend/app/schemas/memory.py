import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

MemoryType = Literal["asset", "repair", "document", "incident", "warranty", "ai_observation"]


class MemoryCreate(BaseModel):
    asset_id: uuid.UUID
    incident_id: uuid.UUID | None = None
    memory_type: MemoryType
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=50_000)
    source_type: str = Field(min_length=1, max_length=80)
    source_id: uuid.UUID | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    occurred_at: datetime | None = None
    importance_score: Decimal | None = Field(default=None, ge=0, le=1)
    confidence: Decimal | None = Field(default=None, ge=0, le=1)
    embedding: list[float] | None = None

    @model_validator(mode="after")
    def validate_embedding(self) -> "MemoryCreate":
        if self.embedding is not None and len(self.embedding) != 1536:
            raise ValueError("embedding must contain exactly 1536 values")
        return self


class MemoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    user_id: uuid.UUID
    asset_id: uuid.UUID
    incident_id: uuid.UUID | None
    memory_type: str
    title: str
    content: str
    source_type: str
    source_id: uuid.UUID | None
    metadata: dict[str, Any] = Field(validation_alias="metadata_")
    importance_score: Decimal
    confidence: Decimal
    occurred_at: datetime
    created_at: datetime


class MemorySearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=10_000)
    asset_id: uuid.UUID | None = None
    memory_types: list[MemoryType] = Field(default_factory=list)
    limit: int = Field(default=10, ge=1, le=100)
    minimum_similarity: float = Field(default=0.0, ge=-1, le=1)
    embedding: list[float] | None = None

    @model_validator(mode="after")
    def validate_embedding(self) -> "MemorySearchRequest":
        if self.embedding is not None and len(self.embedding) != 1536:
            raise ValueError("embedding must contain exactly 1536 values")
        return self


class MemorySearchResult(BaseModel):
    memory: MemoryRead
    similarity: float
