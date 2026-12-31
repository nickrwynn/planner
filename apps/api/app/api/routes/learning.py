from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_from_request
from app.schemas.learning import KgEdgeCreate, KgNodeCreate, KgNodeUpdate, LearningEventCreate, MethodObservationCreate
from app.services import learning as learning_service

router = APIRouter(prefix="/learning", tags=["learning"])


def _node(n):
    return {
        "id": str(n.id),
        "node_type": n.node_type,
        "title": n.title,
        "body": n.body,
        "provenance": n.provenance,
        "confidence": n.confidence,
        "user_corrected": n.user_corrected,
        "knowledge_kind": n.knowledge_kind,
    }


@router.get("/graph/nodes")
def list_nodes(db: Session = Depends(get_db_from_request), user=Depends(get_current_user)):
    return [_node(n) for n in learning_service.list_nodes(db, user=user)]


@router.post("/graph/nodes")
def create_node(payload: KgNodeCreate, db: Session = Depends(get_db_from_request), user=Depends(get_current_user)):
    try:
        return _node(learning_service.create_node(db, user=user, data=payload))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.patch("/graph/nodes/{node_id}")
def update_node(
    node_id: UUID,
    payload: KgNodeUpdate,
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    node = learning_service.get_node(db, user=user, node_id=node_id)
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")
    return _node(learning_service.update_node(db, node=node, data=payload))


@router.get("/graph/edges")
def list_edges(db: Session = Depends(get_db_from_request), user=Depends(get_current_user)):
    return [
        {
            "id": str(e.id),
            "source_id": str(e.source_id),
            "target_id": str(e.target_id),
            "rel_type": e.rel_type,
            "provenance": e.provenance,
            "confidence": e.confidence,
            "user_corrected": e.user_corrected,
        }
        for e in learning_service.list_edges(db, user=user)
    ]


@router.post("/graph/edges")
def create_edge(payload: KgEdgeCreate, db: Session = Depends(get_db_from_request), user=Depends(get_current_user)):
    try:
        edge = learning_service.create_edge(db, user=user, data=payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"id": str(edge.id), "ok": True}


@router.post("/events")
def create_event(payload: LearningEventCreate, db: Session = Depends(get_db_from_request), user=Depends(get_current_user)):
    try:
        event = learning_service.record_event(db, user=user, data=payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"id": str(event.id), "ok": True}


@router.get("/state/{concept_id}")
def get_state(concept_id: UUID, db: Session = Depends(get_db_from_request), user=Depends(get_current_user)):
    node = learning_service.get_node(db, user=user, node_id=concept_id)
    if not node:
        raise HTTPException(status_code=404, detail="Concept not found")
    # Rebuild from stored events so a failed or raced rebuild cannot leave stale mastery.
    state = learning_service.rebuild_state(db, user=user, concept_id=concept_id)
    from app.learning.retention import retention_estimate

    live = retention_estimate(
        last_review_at=state.last_review_at,
        stability_hours=state.stability_hours,
        knowledge_kind=node.knowledge_kind,
    )
    return {
        "concept_id": str(concept_id),
        "mastery": state.mastery,
        "retention": live["retention"],
        "uncertainty": state.uncertainty,
        "dimensions": state.dimensions_json,
        "explanation": state.explanation,
        "calibrated_probability": False,
        "independent_successes": state.independent_successes,
        "assisted_successes": state.assisted_successes,
        "last_review_at": state.last_review_at.isoformat() if state.last_review_at else None,
        "stability_hours": state.stability_hours,
    }


@router.post("/methods/observations")
def add_observation(
    payload: MethodObservationCreate,
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    row = learning_service.add_observation(db, user=user, data=payload)
    return {"id": str(row.id), "ok": True}


@router.get("/methods/effectiveness")
def effectiveness(db: Session = Depends(get_db_from_request), user=Depends(get_current_user)):
    return {"methods": learning_service.effectiveness_report(db, user=user)}


@router.get("/demand")
def demand(
    mastery_aware: bool = False,
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    from app.learning.demand import learning_demand

    return learning_demand(db, user=user, mastery_aware=mastery_aware)


@router.post("/duration/estimate")
def duration_estimate(payload: dict, user=Depends(get_current_user)):
    from app.learning.duration import estimate_duration

    _ = user
    return estimate_duration(payload.get("observations") or [], fallback_minutes=int(payload.get("fallback_minutes") or 60))
