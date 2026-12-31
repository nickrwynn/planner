from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class LearningPathDraftRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class LearningPathDraft(BaseModel):
    title: str
    description: str | None = None
    kind: str = "general"
    objectives: list[str] = []
    prior_knowledge: str | None = None
    prerequisites: list[str] = []
    curriculum: list[str] = []
    weekly_minutes_budget: int | None = None
    assumptions: list[str] = []
    recommended_templates: list[str] = []
    estimated_effort_hours: float | None = None
    provider: str = "deterministic"
    saved: bool = False


class LearningPathCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    kind: str = Field(default="general", max_length=40)
    objectives: list[str] | None = None
    target_competence: str | None = None
    prior_knowledge: str | None = None
    prerequisites: list[str] | None = None
    curriculum: list[str] | None = None
    weekly_minutes_budget: int | None = Field(default=None, ge=0, le=10080)
    target_completion_date: str | None = Field(default=None, max_length=20)
    estimated_effort_hours: float | None = Field(default=None, ge=0)


class LearningPathUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    kind: str | None = Field(default=None, max_length=40)
    status: str | None = Field(default=None, max_length=30)
    objectives: list[str] | None = None
    target_competence: str | None = None
    prior_knowledge: str | None = None
    prerequisites: list[str] | None = None
    curriculum: list[str] | None = None
    weekly_minutes_budget: int | None = Field(default=None, ge=0, le=10080)
    target_completion_date: str | None = Field(default=None, max_length=20)
    estimated_effort_hours: float | None = Field(default=None, ge=0)
    code: str | None = Field(default=None, max_length=50)
    term: str | None = Field(default=None, max_length=50)
    color: str | None = Field(default=None, max_length=20)


class LearningPathRead(BaseModel):
    id: UUID
    user_id: UUID
    title: str
    description: str | None
    kind: str
    status: str
    source: str
    source_type: str | None
    source_ref: str | None
    source_institution: str | None
    legacy_course_id: UUID | None
    code: str | None
    term: str | None
    color: str | None
    objectives: list[str] | None = None
    target_competence: str | None
    prior_knowledge: str | None
    prerequisites: list[str] | None = None
    curriculum: list[str] | None = None
    weekly_minutes_budget: int | None
    target_completion_date: str | None
    estimated_effort_hours: float | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
