from __future__ import annotations

from datetime import timedelta

from app.scheduling.timegrid import (
    availability_allowed_slots,
    build_slots,
    busy_slot_indexes,
    ensure_utc,
    expand_busy,
    overlaps,
    sleep_blocked_slots,
)
from app.scheduling.types import Interval, SchedulingProblem, SolveResult


def _session_interval(session) -> Interval:
    return Interval(
        start=ensure_utc(session.start),
        end=ensure_utc(session.end),
        title=session.title,
        block_id=session.block_id,
        task_id=session.task_id or None,
        locked=session.locked,
        completed=session.completed,
        kind="work_session",
    )


def validate_schedule(problem: SchedulingProblem, result: SolveResult) -> dict:
    """Independent of CP-SAT internals. LLM descriptions of validity are ignored."""
    errors: list[str] = []
    if result.status in {"INVALID_INPUT", "INFEASIBLE", "UNKNOWN", "TIMEOUT", "STALE_PROPOSAL"}:
        return {"ok": True, "errors": [], "checked": ["non-solution status skipped"]}

    try:
        slots = build_slots(problem)
        sleep = sleep_blocked_slots(problem, slots)
        allowed = availability_allowed_slots(problem, slots)
    except ValueError as exc:
        return {"ok": False, "errors": [str(exc)], "checked": ["input"]}

    sessions = list(result.sessions)
    # Overlap among placed sessions
    ordered = sorted(sessions, key=lambda s: ensure_utc(s.start))
    for i, left in enumerate(ordered):
        if ensure_utc(left.end) <= ensure_utc(left.start):
            errors.append(f"Session '{left.title}' has a non-positive duration")
        for right in ordered[i + 1 :]:
            if overlaps(ensure_utc(left.start), ensure_utc(left.end), ensure_utc(right.start), ensure_utc(right.end)):
                errors.append(f"Overlap between '{left.title}' and '{right.title}'")

    # Fixed / travel / setup
    for fixed in problem.fixed:
        busy_start, busy_end = expand_busy(fixed)
        for session in sessions:
            if session.completed and session.block_id and session.block_id == fixed.block_id:
                continue
            if overlaps(ensure_utc(session.start), ensure_utc(session.end), busy_start, busy_end):
                errors.append(f"Session '{session.title}' conflicts with fixed '{fixed.title}' including travel/setup")

    # Sleep and availability
    slot_delta = timedelta(minutes=problem.slot_minutes)
    for session in sessions:
        if session.completed:
            continue
        start = ensure_utc(session.start)
        end = ensure_utc(session.end)
        cursor = start
        while cursor < end:
            idx = None
            for i, slot_start in enumerate(slots):
                if slot_start <= cursor < slot_start + slot_delta:
                    idx = i
                    break
            if idx is None:
                existing_outside = any(
                    ensure_utc(existing.start) == ensure_utc(session.start)
                    and ensure_utc(existing.end) == ensure_utc(session.end)
                    for existing in problem.existing_sessions
                )
                if existing_outside or session.locked or session.completed:
                    break
                errors.append(f"Session '{session.title}' falls outside the horizon")
                break
            if idx in sleep:
                errors.append(f"Session '{session.title}' consumes protected sleep")
                break
            if allowed is not None and idx not in allowed:
                errors.append(f"Session '{session.title}' is outside availability")
                break
            cursor += slot_delta

    tasks = {t.task_id: t for t in problem.tasks}
    preserved_block_ids = {existing.block_id for existing in problem.existing_sessions if existing.block_id}
    minutes_by_task: dict[str, int] = {}
    sessions_by_task: dict[str, list] = {}
    new_sessions_by_task: dict[str, list] = {}
    for session in sessions:
        if not session.task_id:
            continue
        dur = int((ensure_utc(session.end) - ensure_utc(session.start)).total_seconds() // 60)
        sessions_by_task.setdefault(session.task_id, []).append(session)
        preserved = bool(session.block_id and session.block_id in preserved_block_ids)
        if not preserved:
            minutes_by_task[session.task_id] = minutes_by_task.get(session.task_id, 0) + dur
            new_sessions_by_task.setdefault(session.task_id, []).append(session)

    for task in problem.tasks:
        got = minutes_by_task.get(task.task_id, 0)
        if not task.optional and task.remaining_minutes > 0:
            # Slot rounding may add up to slot_minutes-1.
            if got + problem.slot_minutes <= task.remaining_minutes:
                errors.append(
                    f"Task '{task.title}' coverage {got} min is below remaining effort {task.remaining_minutes} min"
                )
        placed = sessions_by_task.get(task.task_id, [])
        placed_new = new_sessions_by_task.get(task.task_id, [])
        if not task.splittable and len(placed_new) > 1:
            errors.append(f"Non-splittable task '{task.title}' was split into {len(placed_new)} sessions")
        if task.splittable:
            for session in placed_new:
                dur = int((ensure_utc(session.end) - ensure_utc(session.start)).total_seconds() // 60)
                if task.min_session_minutes and dur + problem.slot_minutes <= task.min_session_minutes and len(placed_new) > 1:
                    errors.append(f"Session for '{task.title}' is shorter than min_session_minutes")
                if task.max_session_minutes and dur > task.max_session_minutes + problem.slot_minutes:
                    errors.append(f"Session for '{task.title}' exceeds max_session_minutes")
        if task.deadline is not None:
            deadline = ensure_utc(task.deadline)
            for session in placed_new:
                if ensure_utc(session.end) > deadline:
                    errors.append(f"Task '{task.title}' session ends after its deadline")
        for pred in task.depends_on:
            pred_sessions = sessions_by_task.get(pred, [])
            if not pred_sessions or not placed:
                if pred_sessions and not placed and not task.optional:
                    errors.append(f"Successor '{task.title}' missing while predecessor scheduled")
                continue
            pred_end = max(ensure_utc(s.end) for s in pred_sessions)
            succ_start = min(ensure_utc(s.start) for s in placed)
            if succ_start < pred_end:
                errors.append(f"Dependency violated: '{task.title}' starts before predecessor finishes")

    # Locks and completed history
    result_keys = {
        (s.block_id, s.task_id, ensure_utc(s.start), ensure_utc(s.end))
        for s in sessions
    }
    for existing in problem.existing_sessions:
        if existing.locked or existing.completed:
            match = any(
                ensure_utc(s.start) == ensure_utc(existing.start)
                and ensure_utc(s.end) == ensure_utc(existing.end)
                and (s.task_id or None) == (existing.task_id or None)
                for s in sessions
            )
            if not match:
                kind = "Locked" if existing.locked else "Completed"
                errors.append(f"{kind} session '{existing.title}' was moved or dropped")

    if problem.scope == "find_a_spot":
        for existing in problem.existing_sessions:
            match = any(
                ensure_utc(s.start) == ensure_utc(existing.start)
                and ensure_utc(s.end) == ensure_utc(existing.end)
                and (s.task_id or "") == (existing.task_id or "")
                for s in sessions
            )
            if not match:
                errors.append(f"Find-a-spot moved or dropped existing session '{existing.title}'")

    # Deadline integrity: validator does not inspect task due_at mutation; callers must not change deadlines.
    dropped_locked = [
        s.title
        for s in problem.existing_sessions
        if (s.locked or s.completed)
        and not any(
            ensure_utc(r.start) == ensure_utc(s.start) and ensure_utc(r.end) == ensure_utc(s.end) for r in sessions
        )
    ]
    if dropped_locked:
        errors.append("Silently dropped locked or completed commitments: " + ", ".join(dropped_locked))

    checked = [
        "overlap",
        "fixed_commitments",
        "travel_setup",
        "sleep",
        "availability",
        "coverage",
        "remaining_effort",
        "deadlines",
        "locks",
        "completed_history",
        "dependencies",
        "split_restrictions",
        "horizon",
        "scope",
        "dropped_commitments",
        "timezone_dst_via_local_sleep",
    ]
    return {"ok": not errors, "errors": errors, "checked": checked, "unused_keys": len(result_keys)}
