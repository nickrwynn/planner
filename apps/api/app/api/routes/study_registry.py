from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_from_request
from app.services import study_registry as registry

router = APIRouter(tags=["study-registry"])


class LearningEventCreate(BaseModel):
    event_type: str = Field(min_length=1, max_length=60)
    learning_path_id: UUID | None = None
    template_id: UUID | None = None
    template_version: int | None = None
    method_id: str | None = None
    method_version: int | None = None
    stage_key: str | None = None
    assistance_level: str | None = None
    assessment: dict | None = None
    active_duration_ms: int | None = Field(default=None, ge=0)
    evidence: dict | None = None
    provenance: str | None = None
    score: float | None = None


@router.get("/study-methods")
def list_study_methods(db: Session = Depends(get_db_from_request), user=Depends(get_current_user)):
    _ = user
    return [
        {
            "method_id": m.method_id,
            "version": m.version,
            "display_name": m.display_name,
            "description": m.description,
            "supported_stages": m.supported_stages_json,
            "knowledge_types": m.knowledge_types_json,
            "config_schema": m.config_schema_json,
            "handler_key": m.handler_key,
            "assessment_strategy": m.assessment_strategy,
            "estimated_minutes": m.estimated_minutes,
            "requires_ai": m.requires_ai,
            "offline_capable": m.offline_capable,
        }
        for m in registry.list_methods(db)
    ]


@router.get("/study-stages")
def list_study_stages(user=Depends(get_current_user)):
    _ = user
    return [{"key": key, "label": label} for key, label in registry.STAGES]


@router.get("/study-templates")
def list_study_templates(db: Session = Depends(get_db_from_request), user=Depends(get_current_user)):
    return [
        {
            "id": str(t.id),
            "name": t.name,
            "subject_family": t.subject_family,
            "is_default": t.is_default,
            "user_id": str(t.user_id) if t.user_id else None,
            "source_template_id": str(t.source_template_id) if t.source_template_id else None,
            "version": t.current_version,
        }
        for t in registry.list_templates(db, user=user)
    ]


@router.get("/study-templates/{template_id}")
def get_study_template(
    template_id: UUID,
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    detail = registry.template_detail(db, user=user, template_id=template_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Template not found")
    return detail


@router.post("/learning-events")
def create_learning_event(
    payload: LearningEventCreate,
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    data = payload.model_dump()
    data.pop("provenance", None)
    try:
        event = registry.record_event(db, user=user, payload=data, provenance="user")
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "id": str(event.id),
        "event_type": event.event_type,
        "assistance_level": event.assistance_level,
        "provenance": event.provenance,
    }


@router.get("/learning-events")
def list_learning_events(db: Session = Depends(get_db_from_request), user=Depends(get_current_user)):
    from sqlalchemy import select

    from app.models.learning_event import LearningEvent

    rows = (
        db.execute(
            select(LearningEvent)
            .where(LearningEvent.user_id == user.id)
            .order_by(LearningEvent.created_at.desc())
            .limit(100)
        )
        .scalars()
        .all()
    )
    return [
        {
            "id": str(e.id),
            "event_type": e.event_type,
            "method_id": e.method_id,
            "stage_key": e.stage_key,
            "assistance_level": e.assistance_level,
            "active_duration_ms": e.active_duration_ms,
        }
        for e in rows
    ]


class TemplateSaveRequest(BaseModel):
    name: str | None = None
    stages: list[dict]


class ExecutionStartRequest(BaseModel):
    template_id: UUID
    learning_path_id: UUID | None = None
    control_mode: str = "manual"


class SkipStageRequest(BaseModel):
    stage_key: str


class LegacyImportRequest(BaseModel):
    name: str = "Imported template"
    steps: list[dict]


class TemplateProposeRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


@router.put("/study-templates/{template_id}")
def save_study_template(
    template_id: UUID,
    payload: TemplateSaveRequest,
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    try:
        return registry.save_template_version(
            db, user=user, template_id=template_id, stages=payload.stages, name=payload.name
        )
    except ValueError as exc:
        status = 404 if "not found" in str(exc).lower() else 422
        raise HTTPException(status_code=status, detail=str(exc)) from exc


@router.post("/study-templates/{template_id}/restore/{version}")
def restore_study_template(
    template_id: UUID,
    version: int,
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    try:
        return registry.restore_template_version(db, user=user, template_id=template_id, version=version)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/study-executions")
def start_study_execution(
    payload: ExecutionStartRequest,
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    try:
        run = registry.start_execution(
            db,
            user=user,
            template_id=payload.template_id,
            learning_path_id=payload.learning_path_id,
            control_mode=payload.control_mode,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "id": str(run.id),
        "template_id": str(run.template_id),
        "template_version": run.template_version,
        "status": run.status,
        "control_mode": run.control_mode,
        "stage_states": run.stage_states_json,
    }


@router.post("/study-executions/{execution_id}/skip-stage")
def skip_execution_stage(
    execution_id: UUID,
    payload: SkipStageRequest,
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    try:
        run = registry.skip_stage(db, user=user, execution_id=execution_id, stage_key=payload.stage_key)
    except ValueError as exc:
        status = 404 if "not found" in str(exc).lower() else 422
        raise HTTPException(status_code=status, detail=str(exc)) from exc
    return {
        "id": str(run.id),
        "stage_states": run.stage_states_json,
        "current_stage_key": run.current_stage_key,
        "status": run.status,
        "completed_at": run.completed_at.isoformat() if run.completed_at else None,
    }


@router.post("/study-gates/failure")
def gate_failure(policy: str | None = None, user=Depends(get_current_user)):
    _ = user
    return registry.apply_gate_failure(policy=policy)


@router.post("/study-templates/import-legacy")
def import_legacy(
    payload: LegacyImportRequest,
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    return registry.import_legacy_template(db, user=user, steps=payload.steps, name=payload.name)


@router.post("/study-templates/propose")
def propose_template(payload: TemplateProposeRequest, user=Depends(get_current_user)):
    _ = user
    return registry.propose_template_from_nl(payload.message)


class ConfusionRequest(BaseModel):
    learning_path_id: UUID | None = None
    note: str | None = None
    representation: str | None = None


class PrerequisiteRequest(BaseModel):
    topic: str
    known: list[str] = []
    failed_item: str | None = None


class MathCheckRequest(BaseModel):
    left: str
    right: str


class TicRequest(BaseModel):
    samples: list[dict]


@router.post("/learning/confusion")
def record_confusion(
    payload: ConfusionRequest,
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    from app.services.learning_methods import next_representation

    nxt = next_representation(payload.representation)
    event = registry.record_event(
        db,
        user=user,
        payload={
            "event_type": "confusion",
            "learning_path_id": payload.learning_path_id,
            "evidence": {"note": payload.note, "next_representation": nxt},
            "provenance": "user",
        },
    )
    return {"id": str(event.id), "next_representation": nxt}


@router.post("/learning/prerequisites")
def check_prerequisites(payload: PrerequisiteRequest, user=Depends(get_current_user)):
    _ = user
    from app.services.learning_methods import diagnose_prerequisites

    return diagnose_prerequisites(topic=payload.topic, known=payload.known, failed_item=payload.failed_item)


@router.post("/learning/math-check")
def math_check(payload: MathCheckRequest, user=Depends(get_current_user)):
    _ = user
    from app.services.learning_methods import validate_numeric_equivalence

    return validate_numeric_equivalence(payload.left, payload.right)


@router.post("/learning/tic")
def time_to_competence(payload: TicRequest, user=Depends(get_current_user)):
    _ = user
    from app.services.learning_methods import TicSample, compute_tic_ms

    samples = [
        TicSample(active_ms=int(s.get("active_ms") or 0), independent_success=bool(s.get("independent_success")))
        for s in payload.samples
    ]
    return {"tic_ms": compute_tic_ms(samples)}


@router.get("/learning/knowledge-types")
def knowledge_types(user=Depends(get_current_user)):
    _ = user
    from app.services.learning_methods import ASSISTANCE_LEVELS, KNOWLEDGE_TYPES, REPRESENTATIONS

    return {
        "knowledge_types": KNOWLEDGE_TYPES,
        "assistance_levels": ASSISTANCE_LEVELS,
        "representations": REPRESENTATIONS,
        "learning_styles": None,
    }
