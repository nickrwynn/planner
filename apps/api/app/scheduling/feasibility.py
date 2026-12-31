from __future__ import annotations

from datetime import timedelta

from app.scheduling.timegrid import (
    availability_allowed_slots,
    build_slots,
    busy_slot_indexes,
    sleep_blocked_slots,
)
from app.scheduling.types import SchedulingProblem


def workload_feasibility(problem: SchedulingProblem) -> dict:
    """Compare required effort to schedulable capacity, not raw free hours."""
    slots = build_slots(problem)
    sleep = sleep_blocked_slots(problem, slots)
    allowed = availability_allowed_slots(problem, slots)
    busy = busy_slot_indexes(problem, slots)
    frozen_sessions = [s for s in problem.existing_sessions if s.locked or s.completed]
    if problem.scope == "find_a_spot":
        frozen_sessions = [s for s in problem.existing_sessions if not s.completed]
    if frozen_sessions:
        busy |= busy_slot_indexes(problem, slots, extra=frozen_sessions)

    schedulable = 0
    for idx in range(len(slots)):
        if idx in sleep or idx in busy:
            continue
        if allowed is not None and idx not in allowed:
            continue
        schedulable += 1
    capacity_minutes = schedulable * problem.slot_minutes
    required = sum(max(0, t.remaining_minutes) for t in problem.tasks if not t.optional)
    optional = sum(max(0, t.remaining_minutes) for t in problem.tasks if t.optional)
    shortfall = max(0, required - capacity_minutes)
    horizon_minutes = int((problem.horizon_end - problem.horizon_start).total_seconds() // 60)
    return {
        "horizon_minutes": horizon_minutes,
        "schedulable_capacity_minutes": capacity_minutes,
        "required_effort_minutes": required,
        "optional_effort_minutes": optional,
        "shortfall_minutes": shortfall,
        "feasible_load": shortfall == 0,
        "protected_sleep_minutes": len(sleep) * problem.slot_minutes,
        "notes": (
            "Capacity excludes protected sleep, fixed/locked busy time, travel/setup buffers, "
            "and slots outside availability windows."
        ),
    }


def slot_end(slot_start, slot_minutes: int):
    return slot_start + timedelta(minutes=slot_minutes)
