from __future__ import annotations

from datetime import datetime, timedelta

from ortools.sat.python import cp_model

from app.scheduling.feasibility import workload_feasibility
from app.scheduling.objectives import weights_for
from app.scheduling.timegrid import (
    availability_allowed_slots,
    build_slots,
    busy_slot_indexes,
    ceil_slots,
    ensure_utc,
    interval_slot_indexes,
    sleep_blocked_slots,
)
from app.scheduling.types import Interval, PlacedSession, SchedulableTask, SchedulingProblem, SolveResult
from app.scheduling.validator import validate_schedule


def _invalid(message: str) -> SolveResult:
    return SolveResult(status="INVALID_INPUT", explanation=[message])


def _chunks_for(task: SchedulableTask, slot_minutes: int) -> list[int]:
    remaining = max(0, int(task.remaining_minutes))
    if remaining <= 0:
        return []
    if not task.splittable:
        return [ceil_slots(remaining, slot_minutes)]
    min_s = max(slot_minutes, int(task.min_session_minutes or slot_minutes))
    max_s = max(min_s, int(task.max_session_minutes or remaining))
    preferred = min(max_s, max(min_s, int(task.preferred_session_minutes or min_s)))
    chunks: list[int] = []
    left = remaining
    while left > 0:
        take = min(preferred, left, max_s)
        if left - take > 0 and left - take < min_s:
            # Keep the tail legal: absorb remainder into this chunk if it still fits max.
            if left <= max_s:
                take = left
            else:
                take = min(max_s, left - min_s) if left - min_s >= min_s else min(left, max_s)
        take = min(take, max_s)
        chunks.append(min(ceil_slots(take, slot_minutes), ceil_slots(max_s, slot_minutes)))
        left -= take
        if take <= 0:
            break
    return [c for c in chunks if c > 0]


def _scope_window(problem: SchedulingProblem) -> tuple[datetime, datetime]:
    start = ensure_utc(problem.horizon_start)
    end = ensure_utc(problem.horizon_end)
    if problem.scope == "today":
        return start, min(end, start + timedelta(days=1))
    if problem.scope == "week":
        return start, min(end, start + timedelta(days=7))
    if problem.scope == "local":
        return start, min(end, start + timedelta(hours=12))
    return start, end


def _frozen_sessions(problem: SchedulingProblem) -> list[Interval]:
    frozen: list[Interval] = []
    window_start, window_end = _scope_window(problem)
    insert_ids = set(problem.insert_task_ids)
    for session in problem.existing_sessions:
        if session.completed or session.locked:
            frozen.append(session)
            continue
        if not session.task_id:
            # Unassigned work sessions are not regenerated from task chunks.
            frozen.append(session)
            continue
        if session.task_id not in {task.task_id for task in problem.tasks}:
            # Covered tasks were omitted because preserved sessions already hold the effort.
            # Keep sessions that preservation already counted; drop only in-window leftovers.
            if session.task_id in set(problem.covered_task_ids):
                start = ensure_utc(session.start)
                end = ensure_utc(session.end)
                if problem.scope == "find_a_spot" or end <= window_start or start >= window_end:
                    frozen.append(session)
                continue
            # Sessions for tasks outside this problem stay on the calendar.
            frozen.append(session)
            continue
        if problem.scope == "find_a_spot":
            frozen.append(session)
            continue
        start = ensure_utc(session.start)
        end = ensure_utc(session.end)
        # Sessions that do not overlap the regeneration window stay put.
        if end <= window_start or start >= window_end:
            frozen.append(session)
            continue
        if problem.scope == "find_a_spot" or (insert_ids and session.task_id not in insert_ids and problem.scope == "find_a_spot"):
            frozen.append(session)
    return frozen


def solve(problem: SchedulingProblem) -> SolveResult:
    weights = weights_for(problem.profile, problem.custom_weights)
    try:
        if problem.allow_hard_relaxation:
            return _invalid("Hard-constraint relaxation requires explicit user approval and is not applied silently")
        if problem.slot_minutes <= 0:
            return _invalid("slot_minutes must be positive")
        slots = build_slots(problem)
        sleep = sleep_blocked_slots(problem, slots)
        allowed = availability_allowed_slots(problem, slots)
    except ValueError as exc:
        return _invalid(str(exc))

    for task in problem.tasks:
        if task.remaining_minutes < 0:
            return _invalid(f"Invalid duration for task {task.task_id}")
        if task.min_session_minutes and task.max_session_minutes and task.min_session_minutes > task.max_session_minutes:
            return _invalid(f"min_session_minutes exceeds max_session_minutes for {task.task_id}")

    feasibility = workload_feasibility(problem)
    frozen = _frozen_sessions(problem)
    busy = busy_slot_indexes(problem, slots, extra=frozen)
    n_slots = len(slots)
    slot_delta = timedelta(minutes=problem.slot_minutes)

    model = cp_model.CpModel()
    chunk_vars: list[dict] = []
    task_end_slot: dict[str, cp_model.IntVar] = {}
    task_start_slot: dict[str, cp_model.IntVar] = {}

    existing_by_task: dict[str, list[Interval]] = {}
    for session in problem.existing_sessions:
        if session.task_id:
            existing_by_task.setdefault(session.task_id, []).append(session)

    movable_existing_ids = {id(s) for s in problem.existing_sessions} - {id(s) for s in frozen}

    for task in problem.tasks:
        chunks = _chunks_for(task, problem.slot_minutes)
        if not chunks:
            continue
        starts: list[cp_model.IntVar] = []
        ends: list[cp_model.IntVar] = []
        for c_idx, duration in enumerate(chunks):
            max_start = n_slots - duration
            if max_start < 0:
                if task.optional:
                    continue
                return SolveResult(
                    status="INFEASIBLE",
                    explanation=[f"Task {task.title} needs {duration} slots but the horizon is shorter"],
                    weights=weights,
                    feasibility=feasibility,
                )
            start = model.NewIntVar(0, max_start, f"start_{task.task_id}_{c_idx}")
            end = model.NewIntVar(duration, n_slots, f"end_{task.task_id}_{c_idx}")
            model.Add(end == start + duration)
            interval = model.NewIntervalVar(start, duration, end, f"iv_{task.task_id}_{c_idx}")
            starts.append(start)
            ends.append(end)
            chunk_vars.append(
                {
                    "task": task,
                    "chunk_index": c_idx,
                    "duration": duration,
                    "start": start,
                    "end": end,
                    "interval": interval,
                }
            )
            # Domain restrictions: cannot start a chunk that overlaps busy/sleep/unavailable/deadline.
            forbidden_starts: list[int] = []
            for s in range(max_start + 1):
                blocked = False
                for offset in range(duration):
                    idx = s + offset
                    if idx in busy or idx in sleep:
                        blocked = True
                        break
                    if allowed is not None and idx not in allowed:
                        blocked = True
                        break
                    slot_end = slots[idx] + slot_delta
                    if task.deadline is not None and slot_end > ensure_utc(task.deadline):
                        blocked = True
                        break
                    if task.earliest_start is not None and slots[idx] < ensure_utc(task.earliest_start):
                        blocked = True
                        break
                    if problem.scope in {"today", "week", "local"}:
                        window_start, window_end = _scope_window(problem)
                        # New work must start and finish inside the regeneration window.
                        if slots[idx] < window_start or slot_end > window_end:
                            blocked = True
                            break
                if blocked:
                    forbidden_starts.append(s)
            if len(forbidden_starts) == max_start + 1:
                if task.optional:
                    # Force this chunk unused by pinning start to 0 and later dropping optional? 
                    # Optional unschedulable: skip adding by making a dummy — handled below if no legal start.
                    model.Add(start == 0)
                    # Mark by setting duration 0 equivalent: we'll detect after solve if optional and overlapping.
                    chunk_vars[-1]["optional_unplaceable"] = True
                else:
                    reasons = [
                        f"No legal placement for '{task.title}' chunk {c_idx + 1}",
                        "Hard constraints (sleep, fixed commitments, availability, deadline) were not relaxed",
                    ]
                    if not feasibility["feasible_load"]:
                        reasons.append(
                            f"Workload shortfall {feasibility['shortfall_minutes']} minutes against schedulable capacity"
                        )
                    return SolveResult(
                        status="INFEASIBLE",
                        explanation=reasons,
                        weights=weights,
                        feasibility=feasibility,
                        unscheduled_task_ids=[task.task_id],
                    )
            elif forbidden_starts:
                model.AddForbiddenAssignments([start], [[s] for s in forbidden_starts])
        if starts:
            t_start = model.NewIntVar(0, n_slots, f"tstart_{task.task_id}")
            t_end = model.NewIntVar(0, n_slots, f"tend_{task.task_id}")
            model.AddMinEquality(t_start, starts)
            model.AddMaxEquality(t_end, ends)
            task_start_slot[task.task_id] = t_start
            task_end_slot[task.task_id] = t_end
            for i in range(len(starts) - 1):
                model.Add(starts[i + 1] >= ends[i])

    if chunk_vars:
        model.AddNoOverlap([c["interval"] for c in chunk_vars if not c.get("optional_unplaceable")])

    # Frozen sessions occupy intervals that new chunks cannot overlap — already in busy slots.
    # Dependencies
    frozen_end_by_task: dict[str, datetime] = {}
    for item in frozen:
        if item.task_id:
            prev = frozen_end_by_task.get(item.task_id)
            end = ensure_utc(item.end)
            if prev is None or end > prev:
                frozen_end_by_task[item.task_id] = end
    for task in problem.tasks:
        for pred in task.depends_on:
            if pred in task_end_slot and task.task_id in task_start_slot:
                model.Add(task_start_slot[task.task_id] >= task_end_slot[pred])
                if pred in frozen_end_by_task:
                    pred_end = frozen_end_by_task[pred]
                    min_start = len(slots)
                    for idx, slot_start in enumerate(slots):
                        if slot_start >= pred_end:
                            min_start = idx
                            break
                    model.Add(task_start_slot[task.task_id] >= min_start)
            elif pred in frozen_end_by_task and task.task_id in task_start_slot:
                pred_end = frozen_end_by_task[pred]
                min_start = len(slots)
                for idx, slot_start in enumerate(slots):
                    if slot_start >= pred_end:
                        min_start = idx
                        break
                model.Add(task_start_slot[task.task_id] >= min_start)
            elif pred not in task_end_slot and pred not in frozen_end_by_task and task.task_id in task_start_slot:
                unfinished = any(item.task_id == pred for item in problem.tasks)
                if unfinished:
                    return SolveResult(
                        status="INFEASIBLE",
                        explanation=[
                            f"Predecessor {pred} is unfinished and unscheduled",
                            "Hard constraints were not relaxed",
                        ],
                        weights=weights,
                        feasibility=feasibility,
                    )

    # Objective
    obj_terms = []
    disruption_vars = []
    for chunk in chunk_vars:
        if chunk.get("optional_unplaceable"):
            continue
        task: SchedulableTask = chunk["task"]
        start = chunk["start"]
        # Deadline risk / early completion: prefer earlier starts, more strongly for high priority.
        early_w = int(weights["L"] * 10 + weights["P"] * 4 + weights["R"] * task.priority)
        if problem.profile == "front_loaded":
            early_w += 20
        if problem.profile == "performance":
            early_w += 10 * max(1, task.cognitive_load)
        obj_terms.append(start * max(1, early_w))

        # Disruption vs original session start when regenerating.
        originals = existing_by_task.get(task.task_id) or []
        if originals and problem.scope != "find_a_spot":
            orig = originals[min(chunk["chunk_index"], len(originals) - 1)]
            orig_slots = interval_slot_indexes(slots, orig.start, orig.end, problem.slot_minutes)
            if orig_slots:
                orig_start = orig_slots[0]
                delta = model.NewIntVar(0, n_slots, f"disp_{task.task_id}_{chunk['chunk_index']}")
                model.AddAbsEquality(delta, start - orig_start)
                disruption_vars.append(delta)
                obj_terms.append(delta * int(weights["D"] * 12))

        if problem.profile == "low_stress":
            # Prefer leaving gaps: slight penalty for late-night adjacent to sleep already handled.
            obj_terms.append(start * int(weights["F"]))
        if problem.profile == "deep_work" and chunk["chunk_index"] > 0:
            prev = next(
                (
                    c
                    for c in chunk_vars
                    if c["task"].task_id == task.task_id and c["chunk_index"] == chunk["chunk_index"] - 1
                ),
                None,
            )
            if prev:
                gap = model.NewIntVar(0, n_slots, f"gap_{task.task_id}_{chunk['chunk_index']}")
                model.Add(gap == start - prev["end"])
                obj_terms.append(gap * int(weights["C"] * 8))

    if obj_terms:
        model.Minimize(sum(obj_terms))

    solver = cp_model.CpSolver()
    timeout = max(0.05, float(problem.timeout_seconds))
    solver.parameters.max_time_in_seconds = timeout
    solver.parameters.num_search_workers = 1
    status_code = solver.Solve(model)

    if status_code == cp_model.INFEASIBLE:
        explanation = [
            "Solver established that no schedule satisfies the modeled hard constraints",
            "Hard constraints were not relaxed",
        ]
        if not feasibility["feasible_load"]:
            explanation.append(
                f"Required {feasibility['required_effort_minutes']} min exceeds schedulable "
                f"{feasibility['schedulable_capacity_minutes']} min (shortfall {feasibility['shortfall_minutes']} min)"
            )
        return SolveResult(
            status="INFEASIBLE",
            explanation=explanation,
            weights=weights,
            feasibility=feasibility,
        )
    if status_code not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        timed_out = solver.WallTime() >= timeout * 0.95 or status_code == cp_model.UNKNOWN
        return SolveResult(
            status="TIMEOUT" if timed_out else "UNKNOWN",
            explanation=[
                "Solver did not establish feasibility or infeasibility",
                "A timeout is not proof that no schedule exists",
            ],
            weights=weights,
            feasibility=feasibility,
        )

    sessions: list[PlacedSession] = []
    # Keep frozen/completed/locked sessions in the result, including those outside the horizon.
    for item in frozen:
        sessions.append(
            PlacedSession(
                task_id=item.task_id or "",
                title=item.title,
                start=ensure_utc(item.start),
                end=ensure_utc(item.end),
                locked=item.locked,
                completed=item.completed,
                block_id=item.block_id,
            )
        )

    unscheduled: list[str] = []
    placed_minutes: dict[str, int] = {}
    for chunk in chunk_vars:
        task = chunk["task"]
        if chunk.get("optional_unplaceable"):
            if task.task_id not in unscheduled:
                unscheduled.append(task.task_id)
            continue
        start_idx = solver.Value(chunk["start"])
        duration = chunk["duration"]
        start_dt = slots[start_idx]
        end_dt = start_dt + slot_delta * duration
        sessions.append(
            PlacedSession(
                task_id=task.task_id,
                title=task.title,
                start=start_dt,
                end=end_dt,
            )
        )
        placed_minutes[task.task_id] = placed_minutes.get(task.task_id, 0) + duration * problem.slot_minutes

    for task in problem.tasks:
        needed = max(0, task.remaining_minutes)
        got = placed_minutes.get(task.task_id, 0)
        if needed and got + problem.slot_minutes < needed and task.task_id not in unscheduled:
            # Allow slot rounding; otherwise unscheduled.
            if got < needed:
                unscheduled.append(task.task_id)

    disruption = 0
    for var in disruption_vars:
        disruption += solver.Value(var) * problem.slot_minutes

    result_status = "OPTIMAL" if status_code == cp_model.OPTIMAL else "FEASIBLE"
    result = SolveResult(
        status=result_status,
        sessions=sorted(sessions, key=lambda s: s.start),
        unscheduled_task_ids=unscheduled,
        explanation=[
            f"Profile {problem.profile} with documented weights {weights}",
            f"Scope {problem.scope}",
        ],
        objective_value=float(solver.ObjectiveValue()) if obj_terms else 0.0,
        weights=weights,
        disruption_minutes=disruption,
        feasibility=feasibility,
    )

    report = validate_schedule(problem, result)
    if not report["ok"]:
        # Independent validator is authoritative. Do not return an invalid "solution".
        return SolveResult(
            status="INFEASIBLE",
            sessions=[],
            explanation=["Independent validator rejected the solver output"] + report["errors"],
            weights=weights,
            feasibility=feasibility,
        )
    if unscheduled and any(not t.optional for t in problem.tasks if t.task_id in unscheduled):
        return SolveResult(
            status="INFEASIBLE",
            explanation=["Mandatory work could not be fully scheduled without dropping commitments"]
            + result.explanation,
            unscheduled_task_ids=unscheduled,
            weights=weights,
            feasibility=feasibility,
        )
    return result
