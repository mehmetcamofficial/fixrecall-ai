import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field


class GuardianAnalyzeRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    save_observation: bool = False
    max_memories: int = Field(default=8, ge=1, le=20)


class WarrantyAssessment(BaseModel):
    status: Literal["active", "expired", "unknown"]
    end_date: date | None = None
    evidence: list[str] = Field(default_factory=list)


class RecurrenceAssessment(BaseModel):
    detected: bool
    count: int
    related_incident_ids: list[uuid.UUID] = Field(default_factory=list)
    related_memory_ids: list[uuid.UUID] = Field(default_factory=list)
    explanation: str


class CauseAssessment(BaseModel):
    cause: str
    confidence: float = Field(ge=0, le=1)
    evidence_memory_ids: list[uuid.UUID] = Field(default_factory=list)


class GuardianEvidence(BaseModel):
    memory_id: uuid.UUID
    memory_type: str
    title: str
    occurred_at: datetime
    similarity: float = Field(ge=-1, le=1)
    source_type: str


class ReasoningResult(BaseModel):
    summary: str
    possible_causes: list[CauseAssessment] = Field(default_factory=list)
    safe_checks: list[str] = Field(default_factory=list)
    requires_professional_service: bool = False
    safety_warning: str | None = None
    recommended_next_action: str
    confidence: float = Field(ge=0, le=1)


class GuardianAnalyzeResponse(ReasoningResult):
    asset_id: uuid.UUID
    question: str
    warranty: WarrantyAssessment
    recurrence: RecurrenceAssessment
    evidence: list[GuardianEvidence]
    provider: Literal["local", "bedrock"]
    development_fallback: bool
    observation_memory_id: uuid.UUID | None = None
    external_action_requires_approval: bool = True
