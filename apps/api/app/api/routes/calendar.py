from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_from_request
from app.schemas.calendar import (
    AlternativesRequest,
    CalendarBlockCreate,
    CalendarBlockRead,
    CalendarBlockUpdate,
    CalendarStateRead,
    CalendarStateUpdate,
    DependencyCreate,
    IntentRequest,
    ProposalAction,
    RestoreRequest,
    SolveRequest,
)
from app.services import calendar as calendar_service

router = APIRouter(prefix="/calendar", tags=["calendar"])


def _state_read(state) -> CalendarStateRead:
    return CalendarStateRead(
        calendar_version=state.calendar_version,
        timezone=state.timezone,
        min_sleep_minutes=state.min_sleep_minutes,
        sleep_start_local=state.sleep_start_local,
        preferences_json=state.preferences_json,
    )


@router.get("/state", response_model=CalendarStateRead)
def get_calendar_state(db: Session = Depends(get_db_from_request), user=Depends(get_current_user)):
    return _state_read(calendar_service.get_or_create_state(db, user=user))


@router.patch("/state", response_model=CalendarStateRead)
def patch_calendar_state(
    payload: CalendarStateUpdate,
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    try:
        state = calendar_service.update_state(db, user=user, data=payload)
    except ValueError as exc:
        if str(exc) == "STALE_PROPOSAL":
            raise HTTPException(status_code=409, detail="STALE_PROPOSAL") from exc
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _state_read(state)


@router.get("/blocks", response_model=list[CalendarBlockRead])
def list_blocks(db: Session = Depends(get_db_from_request), user=Depends(get_current_user)):
    return calendar_service.list_blocks(db, user=user)


@router.post("/blocks", response_model=CalendarBlockRead)
def create_block(
    payload: CalendarBlockCreate,
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    try:
        return calendar_service.create_block(db, user=user, data=payload)
    except ValueError as exc:
        if str(exc) == "STALE_PROPOSAL":
            raise HTTPException(status_code=409, detail="STALE_PROPOSAL") from exc
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.patch("/blocks/{block_id}", response_model=CalendarBlockRead)
def update_block(
    block_id: UUID,
    payload: CalendarBlockUpdate,
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    block = calendar_service.get_block_for_user(db, user=user, block_id=block_id)
    if not block:
        raise HTTPException(status_code=404, detail="Block not found")
    try:
        return calendar_service.update_block(db, user=user, block=block, data=payload)
    except ValueError as exc:
        if str(exc) == "STALE_PROPOSAL":
            raise HTTPException(status_code=409, detail="STALE_PROPOSAL") from exc
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/blocks/{block_id}")
def delete_block(block_id: UUID, db: Session = Depends(get_db_from_request), user=Depends(get_current_user)):
    block = calendar_service.get_block_for_user(db, user=user, block_id=block_id)
    if not block:
        raise HTTPException(status_code=404, detail="Block not found")
    try:
        calendar_service.delete_block(db, user=user, block=block)
    except ValueError as exc:
        if str(exc) == "STALE_PROPOSAL":
            raise HTTPException(status_code=409, detail="STALE_PROPOSAL") from exc
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"ok": True}


@router.post("/dependencies")
def create_dependency(
    payload: DependencyCreate,
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    try:
        edge = calendar_service.add_dependency(
            db,
            user=user,
            predecessor=payload.predecessor_task_id,
            successor=payload.successor_task_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"id": str(edge.id), "ok": True}


@router.post("/solve")
def solve_calendar(
    payload: SolveRequest,
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    proposal = calendar_service.generate_proposal(db, user=user, req=payload)
    return {
        "id": str(proposal.id),
        "status": proposal.status,
        "solver_status": proposal.solver_status,
        "calendar_version": proposal.calendar_version,
        "profile": proposal.profile,
        "scope": proposal.scope,
        "payload": proposal.payload_json,
        "validation": proposal.validation_json,
        "explanation": proposal.explanation_json,
    }


@router.post("/intent")
def parse_calendar_intent(
    payload: IntentRequest,
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    state = calendar_service.get_or_create_state(db, user=user)
    tz = payload.timezone or state.timezone
    from app.scheduling.intent import suggest_intent

    return suggest_intent(payload.text, tz_name=tz)


@router.post("/alternatives")
def calendar_alternatives(
    payload: AlternativesRequest,
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    try:
        return calendar_service.alternatives_for_user(db, user=user, req=payload)
    except ValueError as exc:
        if str(exc) == "STALE_PROPOSAL":
            raise HTTPException(status_code=409, detail="STALE_PROPOSAL") from exc
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/reschedule")
def calendar_reschedule(
    payload: AlternativesRequest,
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    if payload.scope not in {"find_a_spot", "local", "today", "week", "everything"}:
        raise HTTPException(status_code=400, detail="invalid reschedule scope")
    try:
        return calendar_service.alternatives_for_user(db, user=user, req=payload)
    except ValueError as exc:
        if str(exc) == "STALE_PROPOSAL":
            raise HTTPException(status_code=409, detail="STALE_PROPOSAL") from exc
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/from-learning")
def calendar_from_learning(
    payload: AlternativesRequest,
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    try:
        return calendar_service.alternatives_from_learning(db, user=user, req=payload, mastery_aware=False)
    except ValueError as exc:
        if str(exc) == "STALE_PROPOSAL":
            raise HTTPException(status_code=409, detail="STALE_PROPOSAL") from exc
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/from-learning/mastery")
def calendar_from_learning_mastery(
    payload: AlternativesRequest,
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    from app.learning.demand import learning_demand

    demand = learning_demand(db, user=user, mastery_aware=True)
    generated = calendar_service.alternatives_for_user(db, user=user, req=payload)
    generated["demand"] = demand
    generated["calendar_writes_mastery"] = False
    generated["user_must_approve_calendar_changes"] = True
    return generated


@router.post("/feasibility")
def calendar_feasibility(
    payload: SolveRequest,
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    return calendar_service.feasibility_for_user(db, user=user, req=payload)


@router.get("/proposals/{proposal_id}")
def get_proposal(proposal_id: UUID, db: Session = Depends(get_db_from_request), user=Depends(get_current_user)):
    proposal = calendar_service.get_proposal_for_user(db, user=user, proposal_id=proposal_id)
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found")
    return {
        "id": str(proposal.id),
        "status": proposal.status,
        "solver_status": proposal.solver_status,
        "calendar_version": proposal.calendar_version,
        "payload": proposal.payload_json,
        "validation": proposal.validation_json,
        "explanation": proposal.explanation_json,
    }


@router.post("/proposals/{proposal_id}/approve")
def approve_proposal(
    proposal_id: UUID,
    payload: ProposalAction | None = None,
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    proposal = calendar_service.get_proposal_for_user(db, user=user, proposal_id=proposal_id)
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found")
    try:
        approved = calendar_service.approve_proposal(
            db,
            user=user,
            proposal=proposal,
            expected_version=(payload.expected_version if payload else None),
        )
    except ValueError as exc:
        if str(exc) == "STALE_PROPOSAL":
            raise HTTPException(status_code=409, detail="STALE_PROPOSAL") from exc
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"id": str(approved.id), "status": approved.status}


@router.post("/proposals/{proposal_id}/reject")
def reject_proposal(proposal_id: UUID, db: Session = Depends(get_db_from_request), user=Depends(get_current_user)):
    proposal = calendar_service.get_proposal_for_user(db, user=user, proposal_id=proposal_id)
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found")
    try:
        rejected = calendar_service.reject_proposal(db, user=user, proposal=proposal)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"id": str(rejected.id), "status": rejected.status}


@router.post("/undo")
def undo_calendar(db: Session = Depends(get_db_from_request), user=Depends(get_current_user)):
    try:
        state = calendar_service.undo_last(db, user=user)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _state_read(state)


@router.post("/restore")
def restore_calendar(
    payload: RestoreRequest,
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    snapshot = calendar_service.get_snapshot_for_user(db, user=user, snapshot_id=payload.snapshot_id)
    if not snapshot:
        raise HTTPException(status_code=404, detail="Snapshot not found")
    try:
        state = calendar_service.restore_snapshot(
            db, user=user, snapshot=snapshot, expected_version=payload.expected_version
        )
    except ValueError as exc:
        if str(exc) == "STALE_PROPOSAL":
            raise HTTPException(status_code=409, detail="STALE_PROPOSAL") from exc
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _state_read(state)
