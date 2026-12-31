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
