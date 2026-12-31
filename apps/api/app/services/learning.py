from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.learning.effectiveness import method_effectiveness
from app.learning.mastery import estimate_mastery
from app.learning.retention import next_stability, retention_estimate
from app.models.learning import KgEdge, KgNode, LearnerState, MethodObservation
from app.models.learning_event import LearningEvent
from app.models.user import User
from app.schemas.learning import KgEdgeCreate, KgNodeCreate, KgNodeUpdate, LearningEventCreate, MethodObservationCreate

NODE_TYPES = {
    "learning_path",
    "course",
    "chapter",
    "concept",
    "skill",
    "definition",
    "theorem",
    "formula",
    "procedure",
    "resource",
    "assignment",
    "problem",
    "assessment",
    "misconception",
    "project",
}
REL_TYPES = {
    "requires",
    "explains",
    "tests",
    "applies",
    "contrasts_with",
    "is_part_of",
    "depends_on",
    "generalizes",
    "specializes",
    "demonstrates",
    "reinforces",
}


def list_nodes(db: Session, *, user: User) -> list[KgNode]:
    return list(db.execute(select(KgNode).where(KgNode.user_id == user.id).order_by(KgNode.created_at.desc())).scalars())


def get_node(db: Session, *, user: User, node_id: UUID) -> KgNode | None:
    return db.execute(select(KgNode).where(KgNode.id == node_id, KgNode.user_id == user.id)).scalar_one_or_none()


def create_node(db: Session, *, user: User, data: KgNodeCreate) -> KgNode:
    if data.node_type not in NODE_TYPES:
        raise ValueError("invalid node_type")
    node = KgNode(user_id=user.id, **data.model_dump())
    db.add(node)
    db.commit()
    db.refresh(node)
    return node


def update_node(db: Session, *, node: KgNode, data: KgNodeUpdate) -> KgNode:
    payload = data.model_dump(exclude_unset=True)
    for key, value in payload.items():
        setattr(node, key, value)
    node.user_corrected = True
    db.add(node)
    db.commit()
    db.refresh(node)
    return node


def create_edge(db: Session, *, user: User, data: KgEdgeCreate) -> KgEdge:
    if data.rel_type not in REL_TYPES:
        raise ValueError("invalid rel_type")
    if not get_node(db, user=user, node_id=data.source_id) or not get_node(db, user=user, node_id=data.target_id):
        raise ValueError("node not found")
    edge = KgEdge(user_id=user.id, **data.model_dump())
    db.add(edge)
    db.commit()
    db.refresh(edge)
    return edge


def list_edges(db: Session, *, user: User) -> list[KgEdge]:
    return list(db.execute(select(KgEdge).where(KgEdge.user_id == user.id)).scalars())


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def record_event(db: Session, *, user: User, data: LearningEventCreate) -> LearningEvent:
    if data.concept_id and not get_node(db, user=user, node_id=data.concept_id):
        raise ValueError("concept not found")
    occurred_at = _as_utc(data.occurred_at or datetime.now(timezone.utc))
    if occurred_at > datetime.now(timezone.utc):
        raise ValueError("occurred_at cannot be in the future")
    event = LearningEvent(
        user_id=user.id,
        concept_id=data.concept_id,
        event_type=data.event_type,
        method_id=data.method_id,
        assistance_level=data.assistance_level,
        outcome=data.outcome,
        active_seconds=data.active_seconds,
        evidence_json=data.evidence_json,
        provenance=data.provenance,
        occurred_at=occurred_at,
    )
    db.add(event)
    db.flush()
    if data.concept_id:
        rebuild_state(db, user=user, concept_id=data.concept_id, commit=False)
    db.commit()
    db.refresh(event)
    return event


def rebuild_state(
    db: Session, *, user: User, concept_id: UUID, commit: bool = True, _attempt: int = 0
) -> LearnerState:
    node = get_node(db, user=user, concept_id=concept_id) if False else get_node(db, user=user, node_id=concept_id)
    events = list(
        db.execute(
            select(LearningEvent)
            .where(LearningEvent.user_id == user.id, LearningEvent.concept_id == concept_id)
            .order_by(LearningEvent.occurred_at.asc(), LearningEvent.created_at.asc())
        ).scalars()
    )
    payload = [
        {
            "event_type": e.event_type,
            "outcome": e.outcome,
            "assistance_level": e.assistance_level,
            "evidence_json": e.evidence_json,
        }
        for e in events
    ]
    mastery = estimate_mastery(payload)
    state = db.execute(
        select(LearnerState)
        .where(LearnerState.user_id == user.id, LearnerState.concept_id == concept_id)
        .with_for_update()
    ).scalar_one_or_none()
    if not state:
        state = LearnerState(user_id=user.id, concept_id=concept_id, stability_hours=24.0)
    # Replay from the baseline so rebuilds stay a function of event history.
    stability = 24.0
    last_success = None
    successes = 0
    failures = 0
    for event in events:
        outcome = str(event.outcome or "").lower()
        etype = str(event.event_type or "")
        if outcome in {"skipped", "abandoned", "incomplete"} or etype in {"activity_skipped", "activity_abandoned"}:
            continue
        success_outcome = outcome in {"passed", "success", "completed_independent"}
        # An explicit successful outcome wins over a failed event type.
        failed = outcome == "failed" or (etype == "assessment_failed" and not success_outcome)
        success = (not failed) and (
            success_outcome or etype in {"assessment_passed", "concept_demonstrated"}
        )
        if success:
            successes += 1
            last_success = event.occurred_at or event.created_at
            stability = next_stability(
                stability, success=True, knowledge_kind=node.knowledge_kind if node else None
            )
        elif failed:
            failures += 1
            stability = next_stability(
                stability, success=False, knowledge_kind=node.knowledge_kind if node else None
            )
    state.stability_hours = stability
    retention = retention_estimate(
        last_review_at=last_success,
        stability_hours=state.stability_hours,
        knowledge_kind=node.knowledge_kind if node else None,
    )
    state.mastery = mastery["mastery"]
    state.retention = retention["retention"]
    state.last_review_at = last_success
    state.successful_retrievals = successes
    state.failed_retrievals = failures
    state.independent_successes = mastery["independent_successes"]
    state.assisted_successes = mastery["assisted_successes"]
    state.transfer_successes = mastery["transfer_successes"]
    state.uncertainty = mastery["uncertainty"]
    state.dimensions_json = mastery["dimensions"]
    state.explanation = mastery["explanation"]
    db.add(state)
    try:
        with db.begin_nested():
            db.flush()
    except IntegrityError:
        # Nested rollback keeps a flushed learning event in the outer transaction.
        if state in db:
            db.expunge(state)
        existing = db.execute(
            select(LearnerState).where(LearnerState.user_id == user.id, LearnerState.concept_id == concept_id)
        ).scalar_one_or_none()
        if existing is None or _attempt >= 3:
            raise
        return rebuild_state(db, user=user, concept_id=concept_id, commit=commit, _attempt=_attempt + 1)
    latest_count = db.execute(
        select(LearningEvent.id).where(LearningEvent.user_id == user.id, LearningEvent.concept_id == concept_id)
    ).all()
    if len(latest_count) != len(events):
        if _attempt >= 3:
            raise RuntimeError("learner state rebuild did not stabilize")
        return rebuild_state(db, user=user, concept_id=concept_id, commit=commit, _attempt=_attempt + 1)
    if commit:
        db.commit()
        db.refresh(state)
    return state


def get_state(db: Session, *, user: User, concept_id: UUID) -> LearnerState | None:
    return db.execute(
        select(LearnerState).where(LearnerState.user_id == user.id, LearnerState.concept_id == concept_id)
    ).scalar_one_or_none()


def add_observation(db: Session, *, user: User, data: MethodObservationCreate) -> MethodObservation:
    row = MethodObservation(user_id=user.id, **data.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def effectiveness_report(db: Session, *, user: User) -> list[dict]:
    rows = list(db.execute(select(MethodObservation).where(MethodObservation.user_id == user.id)).scalars())
    return method_effectiveness(
        [
            {
                "method_id": r.method_id,
                "outcome": r.outcome,
                "independent": r.independent,
                "competence_before": r.competence_before,
                "competence_after": r.competence_after,
            }
            for r in rows
        ]
    )
