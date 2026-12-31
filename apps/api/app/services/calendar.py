from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select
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
from app.scheduling.feasibility import workload_feasibility
from app.scheduling.solver import solve
from app.scheduling.timegrid import ensure_utc
from app.scheduling.types import Interval, SchedulableTask, SchedulingProblem, SolveResult
from app.scheduling.validator import validate_schedule
from app.schemas.calendar import CalendarBlockCreate, CalendarBlockUpdate, CalendarStateUpdate, SolveRequest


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


def bump_version(db: Session, *, user: User, reason: str, detail: dict | None = None) -> CalendarState:
    state = get_or_create_state(db, user=user)
    snapshot_calendar(db, user=user, reason=reason)
    state.calendar_version += 1
    _audit(db, user=user, version=state.calendar_version, action=reason, detail=detail)
    db.add(state)
    db.commit()
    db.refresh(state)
    return state


def snapshot_calendar(db: Session, *, user: User, reason: str) -> ScheduleSnapshot:
    state = get_or_create_state(db, user=user)
    blocks = list_blocks(db, user=user)
    snap = ScheduleSnapshot(
        user_id=user.id,
        calendar_version=state.calendar_version,
        reason=reason,
        snapshot_json={
            "calendar_version": state.calendar_version,
            "timezone": state.timezone,
            "blocks": [
                {
                    "id": str(b.id),
                    "task_id": str(b.task_id) if b.task_id else None,
                    "kind": b.kind,
                    "title": b.title,
                    "start_at": b.start_at.isoformat(),
                    "end_at": b.end_at.isoformat(),
                    "locked": b.locked,
                    "completed": b.completed,
                    "travel_minutes": b.travel_minutes,
                    "setup_minutes": b.setup_minutes,
                    "recovery_minutes": b.recovery_minutes,
                }
                for b in blocks
            ],
        },
    )
    db.add(snap)
    db.commit()
    db.refresh(snap)
    return snap


def update_state(db: Session, *, user: User, data: CalendarStateUpdate) -> CalendarState:
    state = get_or_create_state(db, user=user)
    if data.expected_version is not None and data.expected_version != state.calendar_version:
        raise ValueError("STALE_PROPOSAL")
    if data.timezone is not None:
        state.timezone = data.timezone
    if data.min_sleep_minutes is not None:
        state.min_sleep_minutes = data.min_sleep_minutes
    if data.sleep_start_local is not None:
        state.sleep_start_local = data.sleep_start_local
    if data.preferences_json is not None:
        state.preferences_json = data.preferences_json
    db.add(state)
    db.commit()
    return bump_version(db, user=user, reason="update_state")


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
    block = CalendarBlock(user_id=user.id, **data.model_dump())
    db.add(block)
    db.commit()
    db.refresh(block)
    bump_version(db, user=user, reason="create_block", detail={"block_id": str(block.id)})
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
    for key, value in payload.items():
        setattr(block, key, value)
    if block.end_at <= block.start_at:
        raise ValueError("end_at must be after start_at")
    db.add(block)
    db.commit()
    if task is not None and task.due_at != original_due:
        # Rescheduling a session must never rewrite the assignment deadline.
        task.due_at = original_due
        db.add(task)
        db.commit()
    bump_version(db, user=user, reason="update_block", detail={"block_id": str(block.id)})
    db.refresh(block)
    return block


def delete_block(db: Session, *, user: User, block: CalendarBlock) -> None:
    db.delete(block)
    db.commit()
    bump_version(db, user=user, reason="delete_block")


def add_dependency(db: Session, *, user: User, predecessor: UUID, successor: UUID) -> TaskDependency:
    for task_id in (predecessor, successor):
        task = db.execute(select(Task).where(Task.id == task_id, Task.user_id == user.id)).scalar_one_or_none()
        if not task:
            raise ValueError("task not found")
    edge = TaskDependency(user_id=user.id, predecessor_task_id=predecessor, successor_task_id=successor)
    db.add(edge)
    db.commit()
    db.refresh(edge)
    bump_version(db, user=user, reason="add_dependency")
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
        remaining_sessions = [
            b for b in blocks if b.kind == "work_session" and b.task_id == task.id and b.completed
        ]
        done_minutes = sum(int((b.end_at - b.start_at).total_seconds() // 60) for b in remaining_sessions)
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
        if block.kind == "availability":
            availability.append(interval)
        elif block.kind == "work_session":
            existing_sessions.append(interval)
        elif block.kind in {"event", "fixed_commitment", "sleep", "travel", "recovery"} or block.locked:
            fixed.append(interval)
        elif block.kind == "flexible_commitment" and block.locked:
            fixed.append(interval)

    for task in tasks:
        legacy = _task_interval_from_legacy(task)
        if legacy:
            fixed.append(legacy)

    insert_ids = [str(i) for i in req.insert_task_ids]
    if req.scope == "find_a_spot" and insert_ids:
        problem_tasks = [t for t in problem_tasks if t.task_id in insert_ids or t.task_id not in scheduled_task_ids]
        # Keep already scheduled tasks out of reallocation; their sessions stay frozen.
        problem_tasks = [t for t in problem_tasks if t.task_id in insert_ids]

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
        payload_json=result.as_dict(),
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

    req = SolveRequest(
        horizon_start=_now(),
        horizon_end=_now() + timedelta(days=1),
        profile=proposal.profile,
        scope=proposal.scope,
    )
    # Revalidate against current calendar using stored session payload.
    sessions = proposal.payload_json.get("sessions") or []
    # Rebuild a problem with a wide horizon covering stored sessions.
    starts = [datetime.fromisoformat(s["start"]) for s in sessions] or [_now()]
    ends = [datetime.fromisoformat(s["end"]) for s in sessions] or [_now() + timedelta(hours=1)]
    req.horizon_start = min(starts) - timedelta(hours=1)
    req.horizon_end = max(ends) + timedelta(hours=1)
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

    snapshot_calendar(db, user=user, reason="pre_approve")
    # Replace unlocked incomplete work sessions with proposal sessions.
    existing = [b for b in list_blocks(db, user=user) if b.kind == "work_session" and not b.locked and not b.completed]
    for block in existing:
        db.delete(block)
    db.commit()
    for s in sessions:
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
    db.commit()
    bump_version(db, user=user, reason="approve_proposal", detail={"proposal_id": str(proposal.id)})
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
            .order_by(ScheduleSnapshot.created_at.desc())
        ).scalars()
    )
    if not snaps:
        raise ValueError("nothing to undo")
    return restore_snapshot(db, user=user, snapshot=snaps[0], expected_version=None)


def restore_snapshot(
    db: Session,
    *,
    user: User,
    snapshot: ScheduleSnapshot,
    expected_version: int | None,
) -> CalendarState:
    state = get_or_create_state(db, user=user)
    if expected_version is not None and expected_version != state.calendar_version:
        raise ValueError("STALE_PROPOSAL")
    snapshot_calendar(db, user=user, reason="pre_restore")
    for block in list_blocks(db, user=user):
        db.delete(block)
    db.commit()
    for item in snapshot.snapshot_json.get("blocks") or []:
        db.add(
            CalendarBlock(
                user_id=user.id,
                task_id=UUID(item["task_id"]) if item.get("task_id") else None,
                kind=item["kind"],
                title=item["title"],
                start_at=datetime.fromisoformat(item["start_at"]),
                end_at=datetime.fromisoformat(item["end_at"]),
                locked=bool(item.get("locked")),
                completed=bool(item.get("completed")),
                travel_minutes=int(item.get("travel_minutes") or 0),
                setup_minutes=int(item.get("setup_minutes") or 0),
                recovery_minutes=int(item.get("recovery_minutes") or 0),
                timezone=state.timezone,
            )
        )
    db.commit()
    return bump_version(db, user=user, reason="restore", detail={"snapshot_id": str(snapshot.id)})


def get_snapshot_for_user(db: Session, *, user: User, snapshot_id: UUID) -> ScheduleSnapshot | None:
    return db.execute(
        select(ScheduleSnapshot).where(ScheduleSnapshot.id == snapshot_id, ScheduleSnapshot.user_id == user.id)
    ).scalar_one_or_none()


def feasibility_for_user(db: Session, *, user: User, req: SolveRequest) -> dict:
    problem = build_problem_from_db(db, user=user, req=req)
    return workload_feasibility(problem)
