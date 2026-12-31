from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class KgNodeCreate(BaseModel):
    node_type: str
    title: str = Field(min_length=1, max_length=300)
    body: str | None = None
    provenance: str = "user"
    confidence: float = Field(default=1.0, ge=0, le=1)
    knowledge_kind: str | None = None


class KgNodeUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    body: str | None = None
    user_corrected: bool = True


class KgEdgeCreate(BaseModel):
    source_id: UUID
    target_id: UUID
    rel_type: str
    provenance: str = "user"
    confidence: float = Field(default=1.0, ge=0, le=1)


class LearningEventCreate(BaseModel):
    concept_id: UUID | None = None
    event_type: str
    method_id: str | None = None
    assistance_level: str | None = None
    outcome: str | None = None
    active_seconds: int | None = None
    evidence_json: dict | None = None
    provenance: str = "user"
    occurred_at: datetime | None = None


class MethodObservationCreate(BaseModel):
    method_id: str
    template_key: str | None = None
    active_seconds: int = 0
    competence_before: float | None = None
    competence_after: float | None = None
    independent: bool = False
    assistance_level: str | None = None
    outcome: str = "completed"
