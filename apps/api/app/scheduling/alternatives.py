from __future__ import annotations

from copy import deepcopy

from app.scheduling.solver import solve
from app.scheduling.types import SchedulingProblem, SolveResult
from app.scheduling.validator import validate_schedule

PROFILES = ["balanced", "front_loaded", "performance", "low_stress", "deep_work"]


def _signature(result: SolveResult) -> tuple:
    items = []
    for session in result.sessions:
        items.append((session.task_id, session.start.isoformat(), session.end.isoformat()))
    return tuple(items)


def generate_alternatives(problem: SchedulingProblem, profiles: list[str] | None = None) -> dict:
    chosen = profiles or PROFILES
    alternatives = []
    seen: set[tuple] = set()
    statuses = []
    for profile in chosen:
        candidate = deepcopy(problem)
        candidate.profile = profile
        result = solve(candidate)
        statuses.append(result.status)
        if result.status not in {"OPTIMAL", "FEASIBLE"}:
            continue
        report = validate_schedule(candidate, result)
        if not report["ok"]:
            continue
        sig = _signature(result)
        if sig in seen:
            continue
        seen.add(sig)
        alternatives.append(
            {
                "profile": profile,
                "status": result.status,
                "sessions": [s.as_dict() for s in result.sessions],
                "unscheduled_task_ids": result.unscheduled_task_ids,
                "explanation": result.explanation,
                "weights": result.weights,
                "feasibility": result.feasibility,
                "disruption_minutes": result.disruption_minutes,
                "validation": report,
            }
        )
    message = None
    if not alternatives:
        if any(s in {"TIMEOUT", "UNKNOWN"} for s in statuses) and not any(s == "INFEASIBLE" for s in statuses):
            message = "Solver timed out before establishing feasibility. This is not proof that no schedule exists."
        else:
            message = "No feasible schedule satisfies the hard constraints."
    elif len(alternatives) == 1:
        incomplete = any(status not in {"OPTIMAL", "FEASIBLE"} for status in statuses)
        if incomplete:
            message = "Only one distinct feasible alternative is available from the profiles that completed."
        else:
            message = "Only one feasible schedule exists for the current constraints."
    return {
        "alternatives": alternatives,
        "count": len(alternatives),
        "message": message,
        "solver_statuses": statuses,
    }
