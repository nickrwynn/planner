from __future__ import annotations

import re
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from app.models.calendar import (
    CalendarAuditEvent,
    CalendarBlock,
    CalendarState,
    ScheduleProposal,
    ScheduleSnapshot,
    TaskDependency,
)
from app.models.task import Task
from app.models.user import User
from app.scheduling.alternatives import generate_alternatives
from app.scheduling.feasibility import workload_feasibility
from app.scheduling.intent import parse_intent, suggest_intent
from app.scheduling.solver import solve
from app.scheduling.timegrid import ensure_utc, expand_recurrence
from app.scheduling.types import Interval, SchedulableTask, SchedulingProblem, SolveResult
from app.scheduling.validator import validate_schedule
from app.schemas.calendar import (
    AlternativesRequest,
    CalendarBlockCreate,
    CalendarBlockUpdate,
    CalendarStateUpdate,
    SolveRequest,
)


ALLOWED_KINDS = {
    "event",
    "fixed_commitment",
    "flexible_commitment",
    "work_session",
    "availability",
    "sleep",
    "travel",
    "recovery",
}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def get_or_create_state(db: Session, *, user: User) -> CalendarState:
    state = db.get(CalendarState, user.id)
    if state:
        return state
    state = CalendarState(user_id=user.id, calendar_version=1, timezone="UTC")
    db.add(state)
    db.commit()
    db.refresh(state)
    return state


def _audit(db: Session, *, user: User, version: int, action: str, detail: dict | None = None) -> None:
    db.add(CalendarAuditEvent(user_id=user.id, calendar_version=version, action=action, detail_json=detail))


def bump_version(
    db: Session,
    *,
    user: User,
    reason: str,
    detail: dict | None = None,
    commit: bool = True,
) -> CalendarState:
    state = get_or_create_state(db, user=user)
    current = state.calendar_version
    result = db.execute(
        update(CalendarState)
        .where(CalendarState.user_id == user.id, CalendarState.calendar_version == current)
        .values(calendar_version=current + 1)
    )
    if result.rowcount != 1:
        db.rollback()
        raise ValueError("STALE_PROPOSAL")
    _audit(db, user=user, version=current + 1, action=reason, detail=detail)
    if commit:
        db.commit()
        db.refresh(state)
    return state


def _block_snapshot(block: CalendarBlock) -> dict:
    return {
        "id": str(block.id),
        "task_id": str(block.task_id) if block.task_id else None,
        "kind": block.kind,
        "title": block.title,
        "start_at": block.start_at.isoformat(),
        "end_at": block.end_at.isoformat(),
        "timezone": block.timezone,
        "locked": block.locked,
        "completed": block.completed,
        "splittable": block.splittable,
        "min_session_minutes": block.min_session_minutes,
        "max_session_minutes": block.max_session_minutes,
        "travel_minutes": block.travel_minutes,
        "setup_minutes": block.setup_minutes,
        "recovery_minutes": block.recovery_minutes,
        "remaining_effort_minutes": block.remaining_effort_minutes,
        "estimated_minutes": block.estimated_minutes,
        "actual_minutes": block.actual_minutes,
        "priority": block.priority,
        "cognitive_load": block.cognitive_load,
        "recurrence_rule": block.recurrence_rule,
        "external_calendar_id": block.external_calendar_id,
        "external_event_id": block.external_event_id,
        "source": block.source,
    }


def snapshot_calendar(db: Session, *, user: User, reason: str) -> ScheduleSnapshot:
    state = get_or_create_state(db, user=user)
    blocks = list_blocks(db, user=user)
    deps = list(db.execute(select(TaskDependency).where(TaskDependency.user_id == user.id)).scalars())
    tasks = list(db.execute(select(Task).where(Task.user_id == user.id)).scalars())
    snap = ScheduleSnapshot(
        user_id=user.id,
        calendar_version=state.calendar_version,
        reason=reason,
        snapshot_json={
            "calendar_version": state.calendar_version,
            "timezone": state.timezone,
            "min_sleep_minutes": state.min_sleep_minutes,
            "sleep_start_local": state.sleep_start_local,
            "preferences_json": state.preferences_json,
            "blocks": [_block_snapshot(b) for b in blocks],
            "dependencies": [
                {
                    "predecessor_task_id": str(d.predecessor_task_id),
                    "successor_task_id": str(d.successor_task_id),
                }
                for d in deps
            ],
            "tasks": [
                {
                    "id": str(task.id),
                    "estimated_minutes": task.estimated_minutes,
                    "from_intent": bool((task.logistics_json or {}).get("from_intent")),
                }
                for task in tasks
            ],
        },
    )
    db.add(snap)
    db.flush()
    return snap


def record_snapshot_estimates_after(db: Session, *, user: User, snapshot: ScheduleSnapshot) -> None:
    payload = dict(snapshot.snapshot_json or {})
    current = {
        str(task.id): task.estimated_minutes
        for task in db.execute(select(Task).where(Task.user_id == user.id)).scalars()
    }
    tasks = []
    for item in payload.get("tasks") or []:
        stored = dict(item)
        stored["estimated_minutes_after"] = current.get(stored["id"], stored.get("estimated_minutes"))
        tasks.append(stored)
    payload["tasks"] = tasks
    snapshot.snapshot_json = payload
    flag_modified(snapshot, "snapshot_json")
    db.add(snapshot)
    db.flush()


def update_state(db: Session, *, user: User, data: CalendarStateUpdate) -> CalendarState:
    state = get_or_create_state(db, user=user)
    if data.expected_version is not None and data.expected_version != state.calendar_version:
        raise ValueError("STALE_PROPOSAL")
    snap = snapshot_calendar(db, user=user, reason="pre_update_state")
    if data.timezone is not None:
        state.timezone = data.timezone
    if data.min_sleep_minutes is not None:
        state.min_sleep_minutes = data.min_sleep_minutes
    if data.sleep_start_local is not None:
        state.sleep_start_local = data.sleep_start_local
    if data.preferences_json is not None:
        state.preferences_json = data.preferences_json
    db.add(state)
    record_snapshot_estimates_after(db, user=user, snapshot=snap)
    bump_version(db, user=user, reason="update_state", commit=False)
    db.commit()
    db.refresh(state)
    return state


def list_blocks(db: Session, *, user: User) -> list[CalendarBlock]:
    return list(
        db.execute(
            select(CalendarBlock).where(CalendarBlock.user_id == user.id).order_by(CalendarBlock.start_at.asc())
        ).scalars()
    )


def get_block_for_user(db: Session, *, user: User, block_id: UUID) -> CalendarBlock | None:
    return db.execute(
        select(CalendarBlock).where(CalendarBlock.id == block_id, CalendarBlock.user_id == user.id)
    ).scalar_one_or_none()


def create_block(db: Session, *, user: User, data: CalendarBlockCreate) -> CalendarBlock:
    if data.kind not in ALLOWED_KINDS:
        raise ValueError("invalid block kind")
    if data.end_at <= data.start_at:
        raise ValueError("end_at must be after start_at")
    if data.task_id is not None:
        task = db.execute(select(Task).where(Task.id == data.task_id, Task.user_id == user.id)).scalar_one_or_none()
        if not task:
            raise ValueError("task not found")
    snap = snapshot_calendar(db, user=user, reason="pre_create_block")
    block = CalendarBlock(user_id=user.id, **data.model_dump())
    db.add(block)
    db.flush()
    record_snapshot_estimates_after(db, user=user, snapshot=snap)
    bump_version(db, user=user, reason="create_block", detail={"block_id": str(block.id)}, commit=False)
    db.commit()
    db.refresh(block)
    return block


def update_block(db: Session, *, user: User, block: CalendarBlock, data: CalendarBlockUpdate) -> CalendarBlock:
    state = get_or_create_state(db, user=user)
    if data.expected_version is not None and data.expected_version != state.calendar_version:
        raise ValueError("STALE_PROPOSAL")
    original_due = None
    task = None
    if block.task_id:
        task = db.get(Task, block.task_id)
        if task:
            original_due = task.due_at
    payload = data.model_dump(exclude_unset=True)
    payload.pop("expected_version", None)
    next_start = ensure_utc(payload.get("start_at", block.start_at))
    next_end = ensure_utc(payload.get("end_at", block.end_at))
    if next_end <= next_start:
        raise ValueError("end_at must be after start_at")
    snap = snapshot_calendar(db, user=user, reason="pre_update_block")
    for key, value in payload.items():
        setattr(block, key, value)
    db.add(block)
    if task is not None and task.due_at != original_due:
        # Rescheduling a session must never rewrite the assignment deadline.
        task.due_at = original_due
        db.add(task)
    record_snapshot_estimates_after(db, user=user, snapshot=snap)
    bump_version(db, user=user, reason="update_block", detail={"block_id": str(block.id)}, commit=False)
    db.commit()
    db.refresh(block)
    return block


def delete_block(db: Session, *, user: User, block: CalendarBlock) -> None:
    snap = snapshot_calendar(db, user=user, reason="pre_delete_block")
    db.delete(block)
    record_snapshot_estimates_after(db, user=user, snapshot=snap)
    bump_version(db, user=user, reason="delete_block", commit=False)
    db.commit()


def add_dependency(db: Session, *, user: User, predecessor: UUID, successor: UUID) -> TaskDependency:
    if predecessor == successor:
        raise ValueError("a task cannot depend on itself")
    for task_id in (predecessor, successor):
        task = db.execute(select(Task).where(Task.id == task_id, Task.user_id == user.id)).scalar_one_or_none()
        if not task:
            raise ValueError("task not found")
    snap = snapshot_calendar(db, user=user, reason="pre_add_dependency")
    edge = TaskDependency(user_id=user.id, predecessor_task_id=predecessor, successor_task_id=successor)
    db.add(edge)
    try:
        db.flush()
        record_snapshot_estimates_after(db, user=user, snapshot=snap)
        bump_version(db, user=user, reason="add_dependency", commit=False)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ValueError("dependency already exists or is invalid") from exc
    db.refresh(edge)
    return edge


def _task_interval_from_legacy(task: Task) -> Interval | None:
    logistics = task.logistics_json or {}
    kind = str(logistics.get("kind") or "")
    if kind != "event" or not task.due_at:
        return None
    start = ensure_utc(task.due_at)
    minutes = task.estimated_minutes or 60
    return Interval(
        start=start,
        end=start + timedelta(minutes=minutes),
        title=task.title,
        task_id=str(task.id),
        locked=True,
        kind="event",
    )


def _regen_window(req: SolveRequest) -> tuple[datetime, datetime]:
    start = ensure_utc(req.horizon_start)
    end = ensure_utc(req.horizon_end)
    if req.scope == "today":
        end = min(end, start + timedelta(days=1))
    elif req.scope == "week":
        end = min(end, start + timedelta(days=7))
    elif req.scope == "local":
        end = min(end, start + timedelta(hours=12))
    return start, end


def _overlaps_window(start: datetime, end: datetime, window_start: datetime, window_end: datetime) -> bool:
    return not (ensure_utc(end) <= window_start or ensure_utc(start) >= window_end)


def build_problem_from_db(db: Session, *, user: User, req: SolveRequest) -> SchedulingProblem:
    state = get_or_create_state(db, user=user)
    tasks = list(db.execute(select(Task).where(Task.user_id == user.id)).scalars())
    blocks = list_blocks(db, user=user)
    deps = list(db.execute(select(TaskDependency).where(TaskDependency.user_id == user.id)).scalars())
    depends: dict[str, list[str]] = {}
    for edge in deps:
        depends.setdefault(str(edge.successor_task_id), []).append(str(edge.predecessor_task_id))

    scheduled_task_ids = {str(b.task_id) for b in blocks if b.kind == "work_session" and b.task_id}
    problem_tasks: list[SchedulableTask] = []
    covered_task_ids: list[str] = []
    for task in tasks:
        logistics = task.logistics_json or {}
        if str(logistics.get("kind") or "") == "event":
            continue
        if task.status == "done":
            continue
        remaining = task.estimated_minutes if task.estimated_minutes is not None else 60
        preserved_sessions = []
        for b in blocks:
            if b.kind != "work_session" or b.task_id != task.id:
                continue
            if b.completed or b.locked:
                preserved_sessions.append(b)
            elif req.scope == "find_a_spot":
                preserved_sessions.append(b)
            elif req.scope in {"today", "week", "local"}:
                start = ensure_utc(b.start_at)
                window_start = ensure_utc(req.horizon_start)
                window_end = ensure_utc(req.horizon_end)
                if req.scope == "today":
                    window_end = min(window_end, window_start + timedelta(days=1))
                elif req.scope == "week":
                    window_end = min(window_end, window_start + timedelta(days=7))
                else:
                    window_end = min(window_end, window_start + timedelta(hours=12))
                end = ensure_utc(b.end_at)
                # Match the solver: an unlocked session that overlaps the window is regenerated.
                if end <= window_start or start >= window_end:
                    preserved_sessions.append(b)
        done_minutes = 0
        preserved_ids = {str(b.id) for b in preserved_sessions}
        for b in preserved_sessions:
            interval = Interval(
                start=ensure_utc(b.start_at),
                end=ensure_utc(b.end_at),
                title=b.title,
                block_id=str(b.id),
                task_id=str(b.task_id) if b.task_id else None,
                locked=b.locked,
                completed=b.completed,
                kind=b.kind,
            )
            # Count only occurrences that belong to this solve, not an unbounded future series.
            cover_end = max(ensure_utc(req.horizon_end), ensure_utc(b.end_at))
            for occ in expand_recurrence(
                interval, ensure_utc(b.start_at), cover_end, b.recurrence_rule, tz_name=state.timezone
            ):
                done_minutes += int((occ.end - occ.start).total_seconds() // 60)
        if req.scope in {"today", "week", "local"}:
            window_start, window_end = _regen_window(req)
            for b in blocks:
                if b.kind != "work_session" or b.task_id != task.id or str(b.id) in preserved_ids:
                    continue
                if b.completed or b.locked or not b.recurrence_rule:
                    continue
                interval = Interval(
                    start=ensure_utc(b.start_at),
                    end=ensure_utc(b.end_at),
                    title=b.title,
                    block_id=str(b.id),
                    task_id=str(b.task_id),
                    kind=b.kind,
                )
                cover_end = max(ensure_utc(req.horizon_end), ensure_utc(b.end_at))
                for occ in expand_recurrence(
                    interval, ensure_utc(b.start_at), cover_end, b.recurrence_rule, tz_name=state.timezone
                ):
                    if not _overlaps_window(occ.start, occ.end, window_start, window_end):
                        done_minutes += int((occ.end - occ.start).total_seconds() // 60)
        remaining = max(0, remaining - done_minutes)
        if remaining <= 0:
            covered_task_ids.append(str(task.id))
            continue
        problem_tasks.append(
            SchedulableTask(
                task_id=str(task.id),
                title=task.title,
                remaining_minutes=remaining,
                deadline=ensure_utc(task.due_at) if task.due_at else None,
                splittable=bool(logistics.get("splittable", True)),
                min_session_minutes=int(logistics.get("min_session_minutes") or 30),
                max_session_minutes=int(logistics.get("max_session_minutes") or 120),
                priority=int(task.priority_score or 0),
                depends_on=depends.get(str(task.id), []),
                task_type=task.task_type,
            )
        )

    fixed: list[Interval] = []
    existing_sessions: list[Interval] = []
    availability: list[Interval] = []
    for block in blocks:
        interval = Interval(
            start=ensure_utc(block.start_at),
            end=ensure_utc(block.end_at),
            title=block.title,
            block_id=str(block.id),
            task_id=str(block.task_id) if block.task_id else None,
            locked=block.locked,
            completed=block.completed,
            kind=block.kind,
            travel_minutes=block.travel_minutes,
            setup_minutes=block.setup_minutes,
            recovery_minutes=block.recovery_minutes,
        )
        expanded = expand_recurrence(
            interval, req.horizon_start, req.horizon_end, block.recurrence_rule, tz_name=state.timezone
        )
        targets = expanded
        if block.kind == "availability":
            availability.extend(targets)
        elif block.kind == "work_session":
            sessions_for_block = targets
            if (
                block.recurrence_rule
                and not block.locked
                and not block.completed
                and req.scope in {"today", "week", "local"}
            ):
                window_start, window_end = _regen_window(req)
                if any(
                    _overlaps_window(item.start, item.end, window_start, window_end) for item in sessions_for_block
                ):
                    # Approval keeps a row when any occurrence still carries its id.
                    # Drop the id on frozen occurrences so the series is replaced, not duplicated.
                    sessions_for_block = [
                        item
                        if _overlaps_window(item.start, item.end, window_start, window_end)
                        else replace(item, block_id=None)
                        for item in sessions_for_block
                    ]
            existing_sessions.extend(sessions_for_block)
        elif block.kind in {"event", "fixed_commitment", "sleep", "travel", "recovery", "flexible_commitment"} or block.locked:
            # Flexible commitments occupy time unless a later package makes them movable.
            fixed.extend(targets)

    for task in tasks:
        legacy = _task_interval_from_legacy(task)
        if legacy:
            fixed.append(legacy)

    insert_ids = [str(i) for i in req.insert_task_ids]
    if req.scope == "find_a_spot" and insert_ids:
        needed = set(insert_ids)
        by_id = {t.task_id: t for t in problem_tasks}
        changed = True
        while changed:
            changed = False
            for task_id in list(needed):
                task = by_id.get(task_id)
                if not task:
                    continue
                for pred in task.depends_on:
                    if pred not in needed:
                        needed.add(pred)
                        changed = True
        problem_tasks = [t for t in problem_tasks if t.task_id in needed]

    return SchedulingProblem(
        horizon_start=ensure_utc(req.horizon_start),
        horizon_end=ensure_utc(req.horizon_end),
        timezone=state.timezone,
        min_sleep_minutes=state.min_sleep_minutes,
        sleep_start_local=state.sleep_start_local,
        tasks=problem_tasks,
        fixed=fixed,
        existing_sessions=existing_sessions,
        availability=availability,
        profile=req.profile,
        scope=req.scope,
        custom_weights=req.custom_weights,
        timeout_seconds=req.timeout_seconds,
        insert_task_ids=insert_ids,
        covered_task_ids=covered_task_ids,
    )


def generate_proposal(db: Session, *, user: User, req: SolveRequest) -> ScheduleProposal:
    state = get_or_create_state(db, user=user)
    if req.expected_version is not None and req.expected_version != state.calendar_version:
        proposal = ScheduleProposal(
            user_id=user.id,
            calendar_version=state.calendar_version,
            status="stale",
            profile=req.profile,
            scope=req.scope,
            solver_status="STALE_PROPOSAL",
            payload_json={"status": "STALE_PROPOSAL"},
            explanation_json={"explanation": ["Calendar changed before generation"]},
        )
        db.add(proposal)
        db.commit()
        db.refresh(proposal)
        return proposal
    problem = build_problem_from_db(db, user=user, req=req)
    result = solve(problem)
    report = validate_schedule(problem, result) if result.status in {"OPTIMAL", "FEASIBLE"} else {"ok": True, "errors": []}
    proposal = ScheduleProposal(
        user_id=user.id,
        calendar_version=state.calendar_version,
        status="draft",
        profile=req.profile,
        scope=req.scope,
        solver_status=result.status,
        payload_json={
            **result.as_dict(),
            "insert_task_ids": [str(i) for i in req.insert_task_ids],
            "horizon_start": ensure_utc(req.horizon_start).isoformat(),
            "horizon_end": ensure_utc(req.horizon_end).isoformat(),
        },
        validation_json=report,
        explanation_json={"explanation": result.explanation, "feasibility": result.feasibility},
    )
    db.add(proposal)
    db.commit()
    db.refresh(proposal)
    _audit(db, user=user, version=state.calendar_version, action="generate_proposal", detail={"proposal_id": str(proposal.id)})
    db.commit()
    return proposal


def get_proposal_for_user(db: Session, *, user: User, proposal_id: UUID) -> ScheduleProposal | None:
    return db.execute(
        select(ScheduleProposal).where(ScheduleProposal.id == proposal_id, ScheduleProposal.user_id == user.id)
    ).scalar_one_or_none()


def approve_proposal(db: Session, *, user: User, proposal: ScheduleProposal, expected_version: int | None) -> ScheduleProposal:
    state = get_or_create_state(db, user=user)
    if proposal.status != "draft":
        raise ValueError("proposal is not a draft")
    if expected_version is not None and expected_version != state.calendar_version:
        proposal.status = "stale"
        proposal.solver_status = "STALE_PROPOSAL"
        db.add(proposal)
        db.commit()
        raise ValueError("STALE_PROPOSAL")
    if proposal.calendar_version != state.calendar_version:
        proposal.status = "stale"
        proposal.solver_status = "STALE_PROPOSAL"
        db.add(proposal)
        db.commit()
        raise ValueError("STALE_PROPOSAL")
    if proposal.solver_status not in {"OPTIMAL", "FEASIBLE"}:
        raise ValueError("only feasible proposals can be approved")

    sessions = proposal.payload_json.get("sessions") or []
    insert_ids = [UUID(x) for x in (proposal.payload_json.get("insert_task_ids") or [])]
    horizon_start = proposal.payload_json.get("horizon_start")
    horizon_end = proposal.payload_json.get("horizon_end")
    starts = [datetime.fromisoformat(s["start"]) for s in sessions] or [_now()]
    ends = [datetime.fromisoformat(s["end"]) for s in sessions] or [_now() + timedelta(hours=1)]
    req = SolveRequest(
        horizon_start=datetime.fromisoformat(horizon_start) if horizon_start else min(starts) - timedelta(hours=1),
        horizon_end=datetime.fromisoformat(horizon_end) if horizon_end else max(ends) + timedelta(hours=1),
        profile=proposal.profile,
        scope=proposal.scope,
        insert_task_ids=insert_ids,
    )
    payload = proposal.payload_json or {}
    pending_intent = payload.get("pending_intent")
    if payload.get("from_learning"):
        problem, _demand, synthetic_ids = build_problem_from_learning(
            db,
            user=user,
            req=req,
            mastery_aware=bool(payload.get("mastery_aware")),
        )
        stored_synthetic = set(payload.get("synthetic_task_ids") or [])
        if stored_synthetic - synthetic_ids:
            proposal.status = "stale"
            proposal.solver_status = "STALE_PROPOSAL"
            db.add(proposal)
            db.commit()
            raise ValueError("STALE_PROPOSAL")
        synthetic_ids |= stored_synthetic
    else:
        problem = build_problem_from_db(db, user=user, req=req)
        synthetic_ids = set(payload.get("synthetic_task_ids") or [])
        if pending_intent:
            known_tasks = list(db.execute(select(Task).where(Task.user_id == user.id)).scalars())
            apply_pending_intent_to_problem(
                problem, pending_intent, timezone_name=state.timezone, known_tasks=known_tasks
            )
    rebuilt = SolveResult(
        status=proposal.solver_status,  # type: ignore[arg-type]
        sessions=[],
    )
    from app.scheduling.types import PlacedSession

    rebuilt.sessions = [
        PlacedSession(
            task_id=s.get("task_id") or "",
            title=s.get("title") or "",
            start=datetime.fromisoformat(s["start"]),
            end=datetime.fromisoformat(s["end"]),
            locked=bool(s.get("locked")),
            completed=bool(s.get("completed")),
            block_id=s.get("block_id"),
        )
        for s in sessions
    ]
    report = validate_schedule(problem, rebuilt)
    if not report["ok"]:
        proposal.status = "stale"
        proposal.solver_status = "STALE_PROPOSAL"
        proposal.validation_json = report
        db.add(proposal)
        db.commit()
        raise ValueError("STALE_PROPOSAL")

    for s in sessions:
        if s.get("locked") or s.get("completed"):
            continue
        task_id = s.get("task_id") or None
        if not task_id or task_id in synthetic_ids:
            continue
        task = db.execute(select(Task).where(Task.id == UUID(task_id), Task.user_id == user.id)).scalar_one_or_none()
        if not task or task.status == "done":
            raise ValueError("proposal references a missing or completed task")

    snap = snapshot_calendar(db, user=user, reason="pre_approve")
    id_map: dict[str, str] = {}
    try:
        if pending_intent:
            applied = apply_intent_side_effects(
                db,
                user=user,
                text=pending_intent.get("text") or "",
                pending=pending_intent,
                bump=False,
                commit=False,
            )
            id_map = applied.get("task_id_map") or {}
            _persist_duration_targets(db, user=user, pending=pending_intent, req=req)
        existing_sessions = [b for b in list_blocks(db, user=user) if b.kind == "work_session"]
        existing_by_id = {str(b.id): b for b in existing_sessions}
        kept_ids = {str(s.get("block_id")) for s in sessions if s.get("block_id")}
        for block in existing_sessions:
            if block.locked or block.completed:
                continue
            if str(block.id) in kept_ids:
                # Preserved sessions keep their stored row, including recurrence and buffers.
                continue
            db.delete(block)
        for s in sessions:
            block_id = s.get("block_id")
            if block_id and str(block_id) in existing_by_id:
                continue
            if s.get("locked") or s.get("completed"):
                continue
            task_id = s.get("task_id") or None
            mapped = id_map.get(task_id, task_id) if task_id else None
            learning_key = task_id if task_id in synthetic_ids and (not mapped or mapped in synthetic_ids) else None
            persist_task_id = None if (not mapped or mapped in synthetic_ids) else UUID(mapped)
            db.add(
                CalendarBlock(
                    user_id=user.id,
                    task_id=persist_task_id,
                    kind="work_session",
                    title=s.get("title") or "Work session",
                    start_at=datetime.fromisoformat(s["start"]),
                    end_at=datetime.fromisoformat(s["end"]),
                    timezone=state.timezone,
                    locked=False,
                    completed=False,
                    source="learning" if learning_key else "solver",
                    external_event_id=learning_key,
                )
            )
        proposal.status = "approved"
        db.add(proposal)
        record_snapshot_estimates_after(db, user=user, snapshot=snap)
        bump_version(db, user=user, reason="approve_proposal", detail={"proposal_id": str(proposal.id)}, commit=False)
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(proposal)
    return proposal


def reject_proposal(db: Session, *, user: User, proposal: ScheduleProposal) -> ScheduleProposal:
    if proposal.status != "draft":
        raise ValueError("proposal is not a draft")
    proposal.status = "rejected"
    db.add(proposal)
    db.commit()
    db.refresh(proposal)
    state = get_or_create_state(db, user=user)
    _audit(db, user=user, version=state.calendar_version, action="reject_proposal", detail={"proposal_id": str(proposal.id)})
    db.commit()
    return proposal


def undo_last(db: Session, *, user: User) -> CalendarState:
    snaps = list(
        db.execute(
            select(ScheduleSnapshot)
            .where(ScheduleSnapshot.user_id == user.id)
            .order_by(ScheduleSnapshot.created_at.desc(), ScheduleSnapshot.calendar_version.desc())
        ).scalars()
    )
    if not snaps:
        raise ValueError("nothing to undo")
    target = snaps[0]
    state = restore_snapshot(
        db,
        user=user,
        snapshot=target,
        expected_version=None,
        record_pre_restore=False,
        commit=False,
    )
    db.delete(target)
    db.commit()
    db.refresh(state)
    return state


def restore_snapshot(
    db: Session,
    *,
    user: User,
    snapshot: ScheduleSnapshot,
    expected_version: int | None,
    record_pre_restore: bool = True,
    commit: bool = True,
) -> CalendarState:
    state = get_or_create_state(db, user=user)
    if expected_version is not None and expected_version != state.calendar_version:
        raise ValueError("STALE_PROPOSAL")
    pre_restore = None
    if record_pre_restore:
        pre_restore = snapshot_calendar(db, user=user, reason="pre_restore")
    payload = snapshot.snapshot_json
    try:
        for block in list_blocks(db, user=user):
            db.delete(block)
        for dep in list(db.execute(select(TaskDependency).where(TaskDependency.user_id == user.id)).scalars()):
            db.delete(dep)
        db.flush()
        if payload.get("timezone"):
            state.timezone = payload["timezone"]
        if payload.get("min_sleep_minutes") is not None:
            state.min_sleep_minutes = int(payload["min_sleep_minutes"])
        if payload.get("sleep_start_local"):
            state.sleep_start_local = payload["sleep_start_local"]
        if "preferences_json" in payload:
            state.preferences_json = payload.get("preferences_json")
        db.add(state)
        for item in payload.get("blocks") or []:
            db.add(
                CalendarBlock(
                    user_id=user.id,
                    task_id=UUID(item["task_id"]) if item.get("task_id") else None,
                    kind=item["kind"],
                    title=item["title"],
                    start_at=datetime.fromisoformat(item["start_at"]),
                    end_at=datetime.fromisoformat(item["end_at"]),
                    timezone=item.get("timezone") or state.timezone,
                    locked=bool(item.get("locked")),
                    completed=bool(item.get("completed")),
                    splittable=bool(item.get("splittable", True)),
                    min_session_minutes=item.get("min_session_minutes"),
                    max_session_minutes=item.get("max_session_minutes"),
                    travel_minutes=int(item.get("travel_minutes") or 0),
                    setup_minutes=int(item.get("setup_minutes") or 0),
                    recovery_minutes=int(item.get("recovery_minutes") or 0),
                    remaining_effort_minutes=item.get("remaining_effort_minutes"),
                    estimated_minutes=item.get("estimated_minutes"),
                    actual_minutes=item.get("actual_minutes"),
                    priority=int(item.get("priority") or 0),
                    cognitive_load=int(item.get("cognitive_load") or 1),
                    recurrence_rule=item.get("recurrence_rule"),
                    external_calendar_id=item.get("external_calendar_id"),
                    external_event_id=item.get("external_event_id"),
                    source=item.get("source") or "native",
                )
            )
        for dep in payload.get("dependencies") or []:
            db.add(
                TaskDependency(
                    user_id=user.id,
                    predecessor_task_id=UUID(dep["predecessor_task_id"]),
                    successor_task_id=UUID(dep["successor_task_id"]),
                )
            )
        if "tasks" in payload:
            snap_tasks = {item["id"]: item for item in payload.get("tasks") or []}
            for task in list(db.execute(select(Task).where(Task.user_id == user.id)).scalars()):
                stored = snap_tasks.get(str(task.id))
                if stored is None:
                    if (task.logistics_json or {}).get("from_intent"):
                        db.delete(task)
                    continue
                before = stored.get("estimated_minutes")
                after = stored.get("estimated_minutes_after", before)
                if task.estimated_minutes == after:
                    task.estimated_minutes = before
                    db.add(task)
        if pre_restore is not None:
            record_snapshot_estimates_after(db, user=user, snapshot=pre_restore)
        bump_version(db, user=user, reason="restore", detail={"snapshot_id": str(snapshot.id)}, commit=False)
        if commit:
            db.commit()
            db.refresh(state)
    except Exception:
        db.rollback()
        raise
    return state


def get_snapshot_for_user(db: Session, *, user: User, snapshot_id: UUID) -> ScheduleSnapshot | None:
    return db.execute(
        select(ScheduleSnapshot).where(ScheduleSnapshot.id == snapshot_id, ScheduleSnapshot.user_id == user.id)
    ).scalar_one_or_none()


def feasibility_for_user(db: Session, *, user: User, req: SolveRequest) -> dict:
    problem = build_problem_from_db(db, user=user, req=req)
    return workload_feasibility(problem)


def _saturday_window(constraint: dict, tz_name: str) -> tuple[datetime, datetime]:
    if constraint.get("start_at") and constraint.get("end_at"):
        return (
            ensure_utc(datetime.fromisoformat(constraint["start_at"])),
            ensure_utc(datetime.fromisoformat(constraint["end_at"])),
        )
    return saturday_afternoon_window(tz_name)


# Words that appear in duration fixtures and are not task names by themselves.
_DURATION_TITLE_STOPWORDS = {"long", "twice", "expected", "taking", "assignment"}


def _title_mentioned(title: str, text: str) -> bool:
    cleaned = (title or "").strip().lower()
    if len(cleaned) < 3 or cleaned in _DURATION_TITLE_STOPWORDS:
        return False
    return re.search(rf"(?<!\w){re.escape(cleaned)}(?!\w)", text) is not None


def _duration_clause(text: str) -> str:
    parts = [part.strip() for part in re.split(r"(?<=[.!?])\s+", text) if part.strip()]
    matched = [part for part in parts if "twice as long" in part]
    return " ".join(matched) if matched else text


def _duration_subject(text: str) -> str:
    match = re.search(r"(.+?)\s+(?:(?:is|are)\s+)?(?:taking\s+)?twice as long", text)
    return match.group(1).strip() if match else text


def _known_task_fields(task: object) -> tuple[str, str, str | None]:
    task_id = str(getattr(task, "task_id", None) or getattr(task, "id"))
    return task_id, str(getattr(task, "title", "") or ""), getattr(task, "task_type", None)


def _duration_target_ids(
    problem: SchedulingProblem,
    pending: dict,
    known_tasks: list | None = None,
) -> set[str]:
    text = _duration_subject(_duration_clause(str(pending.get("text") or "").lower()))
    known = [_known_task_fields(task) for task in (known_tasks if known_tasks is not None else problem.tasks)]
    named_known = [item for item in known if _title_mentioned(item[1], text)]
    if named_known:
        longest = max(len(item[1].strip()) for item in named_known)
        named_ids = {item[0] for item in named_known if len(item[1].strip()) == longest}
        schedulable = {task.task_id for task in problem.tasks}
        return named_ids & schedulable
    named = [task for task in problem.tasks if _title_mentioned(task.title or "", text)]
    if named:
        longest = max(len((task.title or "").strip()) for task in named)
        return {task.task_id for task in named if len((task.title or "").strip()) == longest}
    if re.search(r"\bassignment\b", text):
        assignments = [
            task
            for task in problem.tasks
            if (task.task_type or "") == "assignment" or "assignment" in (task.title or "").lower()
        ]
        if len(assignments) == 1:
            return {assignments[0].task_id}
        return set()
    if len(problem.tasks) == 1:
        return {problem.tasks[0].task_id}
    return set()


def _preserved_minutes_for_task(
    db: Session,
    *,
    user: User,
    task: Task,
    req: SolveRequest,
    timezone_name: str,
) -> int:
    blocks = list_blocks(db, user=user)
    preserved_sessions = []
    for block in blocks:
        if block.kind != "work_session" or block.task_id != task.id:
            continue
        if block.completed or block.locked:
            preserved_sessions.append(block)
        elif req.scope == "find_a_spot":
            preserved_sessions.append(block)
        elif req.scope in {"today", "week", "local"}:
            start = ensure_utc(block.start_at)
            window_start = ensure_utc(req.horizon_start)
            window_end = ensure_utc(req.horizon_end)
            if req.scope == "today":
                window_end = min(window_end, window_start + timedelta(days=1))
            elif req.scope == "week":
                window_end = min(window_end, window_start + timedelta(days=7))
            else:
                window_end = min(window_end, window_start + timedelta(hours=12))
            end = ensure_utc(block.end_at)
            if end <= window_start or start >= window_end:
                preserved_sessions.append(block)
    done_minutes = 0
    preserved_ids = {str(block.id) for block in preserved_sessions}
    for block in preserved_sessions:
        interval = Interval(
            start=ensure_utc(block.start_at),
            end=ensure_utc(block.end_at),
            title=block.title,
            block_id=str(block.id),
            task_id=str(block.task_id) if block.task_id else None,
            locked=block.locked,
            completed=block.completed,
            kind=block.kind,
        )
        cover_end = max(ensure_utc(req.horizon_end), ensure_utc(block.end_at))
        for occ in expand_recurrence(
            interval, ensure_utc(block.start_at), cover_end, block.recurrence_rule, tz_name=timezone_name
        ):
            done_minutes += int((occ.end - occ.start).total_seconds() // 60)
    if req.scope in {"today", "week", "local"}:
        window_start, window_end = _regen_window(req)
        for block in blocks:
            if block.kind != "work_session" or block.task_id != task.id or str(block.id) in preserved_ids:
                continue
            if block.completed or block.locked or not block.recurrence_rule:
                continue
            interval = Interval(
                start=ensure_utc(block.start_at),
                end=ensure_utc(block.end_at),
                title=block.title,
                block_id=str(block.id),
                task_id=str(block.task_id),
                kind=block.kind,
            )
            cover_end = max(ensure_utc(req.horizon_end), ensure_utc(block.end_at))
            for occ in expand_recurrence(
                interval, ensure_utc(block.start_at), cover_end, block.recurrence_rule, tz_name=timezone_name
            ):
                if not _overlaps_window(occ.start, occ.end, window_start, window_end):
                    done_minutes += int((occ.end - occ.start).total_seconds() // 60)
    return done_minutes


def _approved_duration_estimate(task: Task, *, multiplier: float, preserved: int) -> int | None:
    base = task.estimated_minutes if task.estimated_minutes is not None else 60
    remaining = max(0, base - preserved)
    if remaining <= 0:
        return None
    return preserved + max(1, int(round(remaining * multiplier)))


def store_duration_estimates(
    db: Session,
    *,
    user: User,
    pending: dict,
    req: SolveRequest,
) -> None:
    multiplier = float(pending.get("duration_multiplier") or 1.0)
    if multiplier == 1.0:
        return
    state = get_or_create_state(db, user=user)
    estimates: dict[str, int] = {}
    for task_id in pending.get("duration_target_ids") or []:
        try:
            parsed = UUID(str(task_id))
        except ValueError:
            continue
        task = db.execute(select(Task).where(Task.id == parsed, Task.user_id == user.id)).scalar_one_or_none()
        if task is None:
            continue
        preserved = _preserved_minutes_for_task(
            db, user=user, task=task, req=req, timezone_name=state.timezone
        )
        approved = _approved_duration_estimate(task, multiplier=multiplier, preserved=preserved)
        if approved is not None:
            estimates[str(task.id)] = approved
    pending["duration_estimates"] = estimates


def _persist_duration_targets(
    db: Session,
    *,
    user: User,
    pending: dict,
    req: SolveRequest | None = None,
) -> None:
    multiplier = float(pending.get("duration_multiplier") or 1.0)
    if multiplier == 1.0:
        return
    stored_estimates = pending.get("duration_estimates")
    state = get_or_create_state(db, user=user)
    for task_id in pending.get("duration_target_ids") or []:
        try:
            parsed = UUID(str(task_id))
        except ValueError:
            continue
        task = db.execute(select(Task).where(Task.id == parsed, Task.user_id == user.id)).scalar_one_or_none()
        if task is None:
            continue
        if isinstance(stored_estimates, dict) and str(task.id) in stored_estimates:
            task.estimated_minutes = int(stored_estimates[str(task.id)])
            db.add(task)
            continue
        preserved = 0
        if req is not None:
            preserved = _preserved_minutes_for_task(
                db, user=user, task=task, req=req, timezone_name=state.timezone
            )
        approved = _approved_duration_estimate(task, multiplier=multiplier, preserved=preserved)
        if approved is None:
            continue
        task.estimated_minutes = approved
        db.add(task)


def _apply_parsed_scope(req: AlternativesRequest, scope: str | None, tz_name: str) -> AlternativesRequest:
    if not scope:
        return req
    update: dict = {"scope": scope}
    if scope == "today":
        from zoneinfo import ZoneInfo

        tz = ZoneInfo(tz_name or "UTC")
        local_start = ensure_utc(req.horizon_start).astimezone(tz)
        day_end = local_start.replace(hour=23, minute=59, second=59, microsecond=0).astimezone(timezone.utc)
        if day_end < ensure_utc(req.horizon_end):
            update["horizon_end"] = day_end
    return req.model_copy(update=update)


def saturday_afternoon_window(tz_name: str, *, now: datetime | None = None) -> tuple[datetime, datetime]:
    from zoneinfo import ZoneInfo

    tz = ZoneInfo(tz_name or "UTC")
    now_local = (now or datetime.now(timezone.utc)).astimezone(tz)
    days = (5 - now_local.weekday()) % 7
    saturday = (now_local + timedelta(days=days)).replace(hour=12, minute=0, second=0, microsecond=0)
    if days == 0 and now_local >= saturday.replace(hour=17):
        saturday = saturday + timedelta(days=7)
    return saturday.astimezone(timezone.utc), (saturday + timedelta(hours=5)).astimezone(timezone.utc)


def apply_pending_intent_to_problem(
    problem: SchedulingProblem,
    pending: dict,
    *,
    timezone_name: str,
    known_tasks: list | None = None,
) -> None:
    multiplier = 1.0
    prefer_personal = False
    for preference in pending.get("preferences") or []:
        if preference.get("type") == "duration_multiplier":
            multiplier = float(preference.get("value") or 1.0)
        if preference.get("type") == "prefer_personal":
            prefer_personal = True
    # Target existing work before newly parsed tasks from the same sentence.
    if multiplier != 1.0:
        if "duration_target_ids" in pending:
            targets = {str(task_id) for task_id in (pending.get("duration_target_ids") or [])}
        else:
            targets = _duration_target_ids(problem, pending, known_tasks=known_tasks)
        pending["duration_multiplier"] = multiplier
        pending["duration_target_ids"] = sorted(targets)
        for task in problem.tasks:
            if task.task_id in targets:
                task.remaining_minutes = max(1, int(round(task.remaining_minutes * multiplier)))
    for item in pending.get("tasks") or []:
        deadline = datetime.fromisoformat(item["due_at"]) if item.get("due_at") else None
        problem.tasks.append(
            SchedulableTask(
                task_id=item["synthetic_id"],
                title=item["title"],
                remaining_minutes=int(item.get("remaining_minutes") or 60),
                deadline=deadline,
                splittable=bool(item.get("splittable", True)),
                task_type=item.get("task_type"),
            )
        )
    for event in pending.get("events") or []:
        problem.fixed.append(
            Interval(
                start=datetime.fromisoformat(event["start_at"]),
                end=datetime.fromisoformat(event["end_at"]),
                title=event.get("title") or "Event",
                locked=True,
                kind="event",
            )
        )
    for constraint in pending.get("constraints") or []:
        if constraint.get("type") == "min_sleep_minutes":
            problem.min_sleep_minutes = max(int(problem.min_sleep_minutes or 0), int(constraint["value"]))
        if constraint.get("type") == "keep_free" and constraint.get("weekday") == "saturday":
            start, end = _saturday_window(constraint, timezone_name)
            problem.fixed.append(
                Interval(start=start, end=end, title="Saturday afternoon free", locked=True, kind="fixed_commitment")
            )
        if constraint.get("type") == "horizon_deadline" and constraint.get("due_at"):
            due = ensure_utc(datetime.fromisoformat(constraint["due_at"]))
            if due < ensure_utc(problem.horizon_end):
                problem.horizon_end = due
            for task in problem.tasks:
                if task.deadline is None or ensure_utc(task.deadline) > due:
                    task.deadline = due
    if prefer_personal:
        for task in problem.tasks:
            title = (task.title or "").lower()
            if "personal" in title or "project" in title:
                task.priority += 5


def build_pending_intent(text: str, *, tz_name: str) -> dict:
    from uuid import uuid4

    parsed = parse_intent(text, tz_name=tz_name)
    tasks = []
    for item in parsed.tasks:
        remaining = int(item.get("remaining_minutes") or 60)
        recurrence = item.get("recurrence") or {}
        count = int(recurrence.get("count") or 1)
        for idx in range(count):
            title = item["title"] if count == 1 else f"{item['title']} {idx + 1}"
            tasks.append(
                {
                    "synthetic_id": str(uuid4()),
                    "title": title,
                    "task_type": item.get("task_type") or "other",
                    "remaining_minutes": remaining,
                    "due_at": item.get("due_at"),
                    "splittable": item.get("splittable", True),
                }
            )
    constraints = []
    for constraint in parsed.constraints:
        item = dict(constraint)
        if item.get("type") == "keep_free" and item.get("weekday") == "saturday":
            start, end = saturday_afternoon_window(tz_name)
            item["start_at"] = start.isoformat()
            item["end_at"] = end.isoformat()
        constraints.append(item)
    return {
        "text": text,
        "tasks": tasks,
        "events": parsed.events,
        "constraints": constraints,
        "preferences": parsed.preferences,
        "scope": parsed.scope,
        "clarification_needed": parsed.clarification_needed,
        "clarification_questions": parsed.clarification_questions,
        "assumptions": parsed.assumptions,
    }


def apply_intent_side_effects(
    db: Session,
    *,
    user: User,
    text: str,
    pending: dict | None = None,
    bump: bool = True,
    commit: bool = True,
) -> dict:
    state = get_or_create_state(db, user=user)
    pending = pending or build_pending_intent(text, tz_name=state.timezone)
    created_tasks = []
    created_events = []
    task_id_map: dict[str, str] = {}

    def _persist() -> None:
        if commit:
            db.commit()
        else:
            db.flush()

    for item in pending.get("tasks") or []:
        due = item.get("due_at")
        task = Task(
            user_id=user.id,
            title=item["title"],
            task_type=item.get("task_type") or "other",
            estimated_minutes=int(item.get("remaining_minutes") or 60),
            due_at=datetime.fromisoformat(due) if due else None,
            logistics_json={"splittable": item.get("splittable", True), "from_intent": True},
        )
        db.add(task)
        _persist()
        db.refresh(task)
        created_tasks.append(str(task.id))
        if item.get("synthetic_id"):
            task_id_map[item["synthetic_id"]] = str(task.id)
    for event in pending.get("events") or []:
        block = CalendarBlock(
            user_id=user.id,
            kind="event",
            title=event["title"],
            start_at=datetime.fromisoformat(event["start_at"]),
            end_at=datetime.fromisoformat(event["end_at"]),
            locked=bool(event.get("locked", True)),
            timezone=state.timezone,
            source="intent",
        )
        db.add(block)
        _persist()
        db.refresh(block)
        created_events.append(str(block.id))
    for constraint in pending.get("constraints") or []:
        if constraint.get("type") == "min_sleep_minutes":
            state.min_sleep_minutes = max(int(state.min_sleep_minutes or 0), int(constraint["value"]))
            db.add(state)
            _persist()
        if constraint.get("type") == "keep_free" and constraint.get("weekday") == "saturday":
            start, end = _saturday_window(constraint, state.timezone)
            db.add(
                CalendarBlock(
                    user_id=user.id,
                    kind="fixed_commitment",
                    title="Saturday afternoon free",
                    start_at=start,
                    end_at=end,
                    locked=True,
                    timezone=state.timezone,
                    source="intent",
                )
            )
            _persist()
    if bump and (created_tasks or created_events or pending.get("constraints")):
        bump_version(db, user=user, reason="apply_intent", commit=commit)
    suggestion = suggest_intent(text or pending.get("text") or "", tz_name=state.timezone)
    suggestion["created_task_ids"] = created_tasks
    suggestion["created_event_ids"] = created_events
    suggestion["task_id_map"] = task_id_map
    return suggestion



def extra_tasks_from_demand(demand: dict) -> list[SchedulableTask]:
    extras: list[SchedulableTask] = []
    for item in demand.get("items") or []:
        if item.get("kind") == "task" or item.get("proposal_only"):
            continue
        minutes = int(item.get("estimated_minutes") or 0)
        synthetic_id = item.get("run_id") or item.get("concept_id")
        if minutes <= 0 or not synthetic_id:
            continue
        extras.append(
            SchedulableTask(
                task_id=str(synthetic_id),
                title=item.get("title") or "Learning session",
                remaining_minutes=minutes,
                deadline=datetime.fromisoformat(item["due_at"]) if item.get("due_at") else None,
                splittable=True,
            )
        )
    return extras


def build_problem_from_learning(
    db: Session,
    *,
    user: User,
    req: SolveRequest,
    mastery_aware: bool,
) -> tuple[SchedulingProblem, dict, set[str]]:
    from app.learning.demand import learning_demand

    demand = learning_demand(db, user=user, mastery_aware=mastery_aware)
    problem = build_problem_from_db(db, user=user, req=req)
    demand_task_ids = {
        str(item["task_id"]) for item in demand.get("items") or [] if item.get("kind") == "task" and item.get("task_id")
    }
    problem.tasks = [task for task in problem.tasks if task.task_id in demand_task_ids]
    extras = extra_tasks_from_demand(demand)
    existing_ids = {task.task_id for task in problem.tasks}
    synthetic_ids: set[str] = set()
    live_learning_ids = {extra.task_id for extra in extras}
    preserved_minutes: dict[str, int] = {}
    learning_keys: dict[str, str] = {}
    now = datetime.now(timezone.utc)
    window_start = ensure_utc(req.horizon_start)
    window_end = ensure_utc(req.horizon_end)
    if req.scope == "today":
        window_end = min(window_end, window_start + timedelta(days=1))
    elif req.scope == "week":
        window_end = min(window_end, window_start + timedelta(days=7))
    elif req.scope == "local":
        window_end = min(window_end, window_start + timedelta(hours=12))
    review_ids = {
        str(item["concept_id"])
        for item in demand.get("items") or []
        if item.get("kind") == "review" and item.get("concept_id")
    }
    for block in list_blocks(db, user=user):
        if block.kind != "work_session" or not block.external_event_id:
            continue
        if block.source != "learning":
            continue
        learning_keys[str(block.id)] = str(block.external_event_id)
        # A completed sitting does not cover the next StudyFlow stage.
        if block.completed:
            continue
        # A finished review does not cover the next time retention falls.
        if block.external_event_id in review_ids and ensure_utc(block.end_at) <= now:
            continue
        start = ensure_utc(block.start_at)
        end = ensure_utc(block.end_at)
        stays_frozen = (
            block.locked
            or req.scope == "find_a_spot"
            or end <= window_start
            or start >= window_end
        )
        # Unlocked in-window sittings are regenerated, so they do not consume remaining demand.
        if not stays_frozen:
            continue
        minutes = int((ensure_utc(block.end_at) - start).total_seconds() // 60)
        preserved_minutes[block.external_event_id] = preserved_minutes.get(block.external_event_id, 0) + minutes
    mapped_sessions = []
    for session in problem.existing_sessions:
        key = learning_keys.get(session.block_id or "")
        if not key:
            mapped_sessions.append(session)
            continue
        # Drop unlocked sittings whose learning demand is gone: a covering task,
        # a finished run, or released review time. Keep completed and in-progress sittings.
        in_progress = ensure_utc(session.start) <= now < ensure_utc(session.end)
        if key not in live_learning_ids and not session.locked and not session.completed and not in_progress:
            continue
        mapped_sessions.append(replace(session, task_id=session.task_id or key))
    problem.existing_sessions = mapped_sessions
    for extra in extras:
        if extra.task_id in existing_ids:
            continue
        extra.remaining_minutes = max(0, extra.remaining_minutes - preserved_minutes.get(extra.task_id, 0))
        if extra.remaining_minutes <= 0:
            synthetic_ids.add(extra.task_id)
            problem.covered_task_ids.append(extra.task_id)
            continue
        problem.tasks.append(extra)
        synthetic_ids.add(extra.task_id)
    return problem, demand, synthetic_ids


def _store_alternatives(
    db: Session,
    *,
    user: User,
    req: AlternativesRequest,
    generated: dict,
    extra_payload: dict | None = None,
) -> dict:
    state = get_or_create_state(db, user=user)
    stored = []
    extra = extra_payload or {}
    for alt in generated["alternatives"]:
        payload = {
            **alt,
            "insert_task_ids": [str(i) for i in req.insert_task_ids],
            "horizon_start": ensure_utc(req.horizon_start).isoformat(),
            "horizon_end": ensure_utc(req.horizon_end).isoformat(),
            **extra,
        }
        proposal = ScheduleProposal(
            user_id=user.id,
            calendar_version=state.calendar_version,
            status="draft",
            profile=alt["profile"],
            scope=req.scope,
            solver_status=alt["status"],
            payload_json=payload,
            validation_json=alt.get("validation"),
            explanation_json={"explanation": alt.get("explanation"), "message": generated.get("message")},
        )
        db.add(proposal)
        db.commit()
        db.refresh(proposal)
        stored.append({"id": str(proposal.id), **payload, "calendar_version": state.calendar_version, "status": "draft"})
    generated["alternatives"] = stored
    generated["calendar_version"] = state.calendar_version
    return generated


def alternatives_for_user(db: Session, *, user: User, req: AlternativesRequest) -> dict:
    state = get_or_create_state(db, user=user)
    if req.expected_version is not None and req.expected_version != state.calendar_version:
        raise ValueError("STALE_PROPOSAL")
    pending = None
    synthetic_ids: list[str] = []
    if req.text:
        pending = build_pending_intent(req.text, tz_name=state.timezone)
        if pending.get("clarification_needed"):
            return {
                "alternatives": [],
                "count": 0,
                "message": "Need a detail before generating a schedule.",
                "clarification_needed": True,
                "clarification_questions": pending.get("clarification_questions") or [],
                "assumptions": pending.get("assumptions") or [],
                "calendar_version": state.calendar_version,
            }
        req = _apply_parsed_scope(req, pending.get("scope"), state.timezone)
    problem = build_problem_from_db(db, user=user, req=req)
    if pending:
        known_tasks = list(db.execute(select(Task).where(Task.user_id == user.id)).scalars())
        apply_pending_intent_to_problem(
            problem, pending, timezone_name=state.timezone, known_tasks=known_tasks
        )
        store_duration_estimates(db, user=user, pending=pending, req=req)
        synthetic_ids = [item["synthetic_id"] for item in pending.get("tasks") or []]
    generated = generate_alternatives(problem, req.profiles)
    return _store_alternatives(
        db,
        user=user,
        req=req,
        generated=generated,
        extra_payload={"pending_intent": pending, "synthetic_task_ids": synthetic_ids},
    )


def alternatives_from_learning(
    db: Session,
    *,
    user: User,
    req: AlternativesRequest,
    mastery_aware: bool = False,
) -> dict:
    # Learning proposals stay drafts. Intent text must not create tasks, events, or constraints.
    safe_req = req.model_copy(update={"text": None})
    state = get_or_create_state(db, user=user)
    if safe_req.expected_version is not None and safe_req.expected_version != state.calendar_version:
        raise ValueError("STALE_PROPOSAL")
    problem, demand, synthetic_ids = build_problem_from_learning(
        db, user=user, req=safe_req, mastery_aware=mastery_aware
    )
    generated = generate_alternatives(problem, safe_req.profiles)
    generated = _store_alternatives(
        db,
        user=user,
        req=safe_req,
        generated=generated,
        extra_payload={
            "from_learning": True,
            "mastery_aware": mastery_aware,
            "synthetic_task_ids": sorted(synthetic_ids),
        },
    )
    generated["demand"] = demand
    generated["calendar_writes_mastery"] = False
    generated["user_must_approve_calendar_changes"] = True
    return generated
