from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class CalendarStateRead(BaseModel):
    calendar_version: int
    timezone: str
    min_sleep_minutes: int
    sleep_start_local: str
    preferences_json: dict | None = None


class CalendarStateUpdate(BaseModel):
    timezone: str | None = None
    min_sleep_minutes: int | None = Field(default=None, ge=0, le=16 * 60)
    sleep_start_local: str | None = None
    preferences_json: dict | None = None
    expected_version: int | None = None


class CalendarBlockCreate(BaseModel):
    task_id: UUID | None = None
    kind: str
    title: str = Field(min_length=1, max_length=300)
    start_at: datetime
    end_at: datetime
    timezone: str = "UTC"
    locked: bool = False
    completed: bool = False
    splittable: bool = True
    min_session_minutes: int | None = None
    max_session_minutes: int | None = None
    travel_minutes: int = 0
    setup_minutes: int = 0
    recovery_minutes: int = 0
    remaining_effort_minutes: int | None = None
    estimated_minutes: int | None = None
    actual_minutes: int | None = None
    priority: int = 0
    cognitive_load: int = 1
    recurrence_rule: str | None = None
    external_calendar_id: str | None = None
    external_event_id: str | None = None
    source: str = "native"


class CalendarBlockUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    start_at: datetime | None = None
    end_at: datetime | None = None
    locked: bool | None = None
    completed: bool | None = None
    travel_minutes: int | None = None
    setup_minutes: int | None = None
    recovery_minutes: int | None = None
    remaining_effort_minutes: int | None = None
    actual_minutes: int | None = None
    expected_version: int | None = None


class CalendarBlockRead(BaseModel):
    id: UUID
    user_id: UUID
    task_id: UUID | None
    kind: str
    title: str
    start_at: datetime
    end_at: datetime
    timezone: str
    locked: bool
    completed: bool
    splittable: bool
    min_session_minutes: int | None
    max_session_minutes: int | None
    travel_minutes: int
    setup_minutes: int
    recovery_minutes: int
    remaining_effort_minutes: int | None
    estimated_minutes: int | None
    actual_minutes: int | None
    priority: int
    cognitive_load: int
    recurrence_rule: str | None
    external_calendar_id: str | None
    external_event_id: str | None
    source: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DependencyCreate(BaseModel):
    predecessor_task_id: UUID
    successor_task_id: UUID


class SolveRequest(BaseModel):
    horizon_start: datetime
    horizon_end: datetime
    profile: str = "balanced"
    scope: str = "everything"
    timeout_seconds: float = Field(default=5.0, ge=0.05, le=30)
    insert_task_ids: list[UUID] = Field(default_factory=list)
    custom_weights: dict[str, float] | None = None
    expected_version: int | None = None


class ProposalAction(BaseModel):
    expected_version: int | None = None


class RestoreRequest(BaseModel):
    snapshot_id: UUID
    expected_version: int | None = None


class IntentRequest(BaseModel):
    text: str
    timezone: str | None = None


class AlternativesRequest(SolveRequest):
    profiles: list[str] | None = None
    text: str | None = None
