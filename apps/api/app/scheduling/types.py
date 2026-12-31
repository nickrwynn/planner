from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Literal

SolverStatus = Literal[
    "OPTIMAL",
    "FEASIBLE",
    "INFEASIBLE",
    "UNKNOWN",
    "TIMEOUT",
    "INVALID_INPUT",
    "STALE_PROPOSAL",
]

Scope = Literal["find_a_spot", "local", "today", "week", "everything"]
Profile = Literal[
    "balanced",
    "front_loaded",
    "performance",
    "low_stress",
    "deep_work",
    "custom",
]


@dataclass(frozen=True)
class Interval:
    start: datetime
    end: datetime
    title: str = ""
    block_id: str | None = None
    task_id: str | None = None
    locked: bool = False
    completed: bool = False
    kind: str = "event"
    travel_minutes: int = 0
    setup_minutes: int = 0
    recovery_minutes: int = 0


@dataclass
class SchedulableTask:
    task_id: str
    title: str
    remaining_minutes: int
    deadline: datetime | None = None
    splittable: bool = True
    min_session_minutes: int = 30
    max_session_minutes: int = 120
    preferred_session_minutes: int = 60
    priority: int = 0
    cognitive_load: int = 1
    optional: bool = False
    depends_on: list[str] = field(default_factory=list)
    earliest_start: datetime | None = None
    task_type: str | None = None


@dataclass
class SchedulingProblem:
    horizon_start: datetime
    horizon_end: datetime
    timezone: str = "UTC"
    min_sleep_minutes: int = 480
    sleep_start_local: str = "23:00"
    tasks: list[SchedulableTask] = field(default_factory=list)
    fixed: list[Interval] = field(default_factory=list)
    existing_sessions: list[Interval] = field(default_factory=list)
    availability: list[Interval] = field(default_factory=list)
    profile: str = "balanced"
    scope: str = "everything"
    custom_weights: dict[str, float] | None = None
    timeout_seconds: float = 5.0
    slot_minutes: int = 15
    allow_hard_relaxation: bool = False
    insert_task_ids: list[str] = field(default_factory=list)
    covered_task_ids: list[str] = field(default_factory=list)


@dataclass
class PlacedSession:
    task_id: str
    title: str
    start: datetime
    end: datetime
    locked: bool = False
    completed: bool = False
    block_id: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "title": self.title,
            "start": self.start.isoformat(),
            "end": self.end.isoformat(),
            "locked": self.locked,
            "completed": self.completed,
            "block_id": self.block_id,
        }


@dataclass
class SolveResult:
    status: SolverStatus
    sessions: list[PlacedSession] = field(default_factory=list)
    unscheduled_task_ids: list[str] = field(default_factory=list)
    explanation: list[str] = field(default_factory=list)
    objective_value: float | None = None
    weights: dict[str, float] = field(default_factory=dict)
    disruption_minutes: int = 0
    feasibility: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "sessions": [s.as_dict() for s in self.sessions],
            "unscheduled_task_ids": list(self.unscheduled_task_ids),
            "explanation": list(self.explanation),
            "objective_value": self.objective_value,
            "weights": dict(self.weights),
            "disruption_minutes": self.disruption_minutes,
            "feasibility": dict(self.feasibility),
        }
