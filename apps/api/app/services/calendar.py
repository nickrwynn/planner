from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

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
        },
    )
    db.add(snap)
    db.flush()
    return snap


def update_state(db: Session, *, user: User, data: CalendarStateUpdate) -> CalendarState:
    state = get_or_create_state(db, user=user)
    if data.expected_version is not None and data.expected_version != state.calendar_version:
        raise ValueError("STALE_PROPOSAL")
    snapshot_calendar(db, user=user, reason="pre_update_state")
    if data.timezone is not None:
        state.timezone = data.timezone
    if data.min_sleep_minutes is not None:
        state.min_sleep_minutes = data.min_sleep_minutes
    if data.sleep_start_local is not None:
        state.sleep_start_local = data.sleep_start_local
    if data.preferences_json is not None:
        state.preferences_json = data.preferences_json
    db.add(state)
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
    snapshot_calendar(db, user=user, reason="pre_create_block")
    block = CalendarBlock(user_id=user.id, **data.model_dump())
    db.add(block)
    db.flush()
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
    snapshot_calendar(db, user=user, reason="pre_update_block")
    for key, value in payload.items():
        setattr(block, key, value)
    db.add(block)
    if task is not None and task.due_at != original_due:
        # Rescheduling a session must never rewrite the assignment deadline.
        task.due_at = original_due
        db.add(task)
    bump_version(db, user=user, reason="update_block", detail={"block_id": str(block.id)}, commit=False)
    db.commit()
    db.refresh(block)
    return block


def delete_block(db: Session, *, user: User, block: CalendarBlock) -> None:
    snapshot_calendar(db, user=user, reason="pre_delete_block")
    db.delete(block)
    bump_version(db, user=user, reason="delete_block", commit=False)
    db.commit()


def add_dependency(db: Session, *, user: User, predecessor: UUID, successor: UUID) -> TaskDependency:
    if predecessor == successor:
        raise ValueError("a task cannot depend on itself")
    for task_id in (predecessor, successor):
        task = db.execute(select(Task).where(Task.id == task_id, Task.user_id == user.id)).scalar_one_or_none()
        if not task:
            raise ValueError("task not found")
    snapshot_calendar(db, user=user, reason="pre_add_dependency")
    edge = TaskDependency(user_id=user.id, predecessor_task_id=predecessor, successor_task_id=successor)
    db.add(edge)
    try:
        db.flush()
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
                if start < window_start or start >= window_end:
                    preserved_sessions.append(b)
        done_minutes = 0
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
        remaining = max(0, remaining - done_minutes)
        if remaining <= 0:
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
            existing_sessions.extend(targets)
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
    problem = build_problem_from_db(db, user=user, req=req)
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
        if not task_id:
            continue
        task = db.execute(select(Task).where(Task.id == UUID(task_id), Task.user_id == user.id)).scalar_one_or_none()
        if not task or task.status == "done":
            raise ValueError("proposal references a missing or completed task")

    snapshot_calendar(db, user=user, reason="pre_approve")
    try:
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
            db.add(
                CalendarBlock(
                    user_id=user.id,
                    task_id=UUID(task_id) if task_id else None,
                    kind="work_session",
                    title=s.get("title") or "Work session",
                    start_at=datetime.fromisoformat(s["start"]),
                    end_at=datetime.fromisoformat(s["end"]),
                    timezone=state.timezone,
                    locked=False,
                    completed=False,
                    source="solver",
                )
            )
        proposal.status = "approved"
        db.add(proposal)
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
    if record_pre_restore:
        snapshot_calendar(db, user=user, reason="pre_restore")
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


def apply_intent_side_effects(db: Session, *, user: User, text: str) -> dict:
    state = get_or_create_state(db, user=user)
    parsed = parse_intent(text, tz_name=state.timezone)
    created_tasks = []
    created_events = []
    for item in parsed.tasks:
        remaining = int(item.get("remaining_minutes") or 60)
        recurrence = item.get("recurrence") or {}
        count = int(recurrence.get("count") or 1)
        for idx in range(count):
            title = item["title"] if count == 1 else f"{item['title']} {idx + 1}"
            due = item.get("due_at")
            task = Task(
                user_id=user.id,
                title=title,
                task_type=item.get("task_type") or "other",
                estimated_minutes=remaining if count == 1 else remaining,
                due_at=datetime.fromisoformat(due) if due else None,
                logistics_json={"splittable": item.get("splittable", True), "from_intent": True},
            )
            db.add(task)
            db.commit()
            db.refresh(task)
            created_tasks.append(str(task.id))
    for event in parsed.events:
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
        db.commit()
        db.refresh(block)
        created_events.append(str(block.id))
    for constraint in parsed.constraints:
        if constraint.get("type") == "min_sleep_minutes":
            state.min_sleep_minutes = int(constraint["value"])
            db.add(state)
            db.commit()
        if constraint.get("type") == "keep_free" and constraint.get("weekday") == "saturday":
            # Next Saturday afternoon 12:00-17:00 local approximated in UTC via state tz.
            from zoneinfo import ZoneInfo

            tz = ZoneInfo(state.timezone)
            now_local = datetime.now(timezone.utc).astimezone(tz)
            days = (5 - now_local.weekday()) % 7
            saturday = (now_local + timedelta(days=days)).replace(hour=12, minute=0, second=0, microsecond=0)
            db.add(
                CalendarBlock(
                    user_id=user.id,
                    kind="fixed_commitment",
                    title="Saturday afternoon free",
                    start_at=saturday.astimezone(timezone.utc),
                    end_at=(saturday + timedelta(hours=5)).astimezone(timezone.utc),
                    locked=True,
                    timezone=state.timezone,
                    source="intent",
                )
            )
            db.commit()
    if created_tasks or created_events or parsed.constraints:
        bump_version(db, user=user, reason="apply_intent")
    suggestion = suggest_intent(text, tz_name=state.timezone)
    suggestion["created_task_ids"] = created_tasks
    suggestion["created_event_ids"] = created_events
    return suggestion


def alternatives_for_user(db: Session, *, user: User, req: AlternativesRequest) -> dict:
    if req.text:
        apply_intent_side_effects(db, user=user, text=req.text)
    problem = build_problem_from_db(db, user=user, req=req)
    generated = generate_alternatives(problem, req.profiles)
    state = get_or_create_state(db, user=user)
    stored = []
    for alt in generated["alternatives"]:
        proposal = ScheduleProposal(
            user_id=user.id,
            calendar_version=state.calendar_version,
            status="draft",
            profile=alt["profile"],
            scope=req.scope,
            solver_status=alt["status"],
            payload_json=alt,
            validation_json=alt.get("validation"),
            explanation_json={"explanation": alt.get("explanation"), "message": generated.get("message")},
        )
        db.add(proposal)
        db.commit()
        db.refresh(proposal)
        stored.append({"id": str(proposal.id), **alt, "calendar_version": state.calendar_version, "status": "draft"})
    generated["alternatives"] = stored
    generated["calendar_version"] = state.calendar_version
    return generated
