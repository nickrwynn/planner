from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_from_request
from app.ai.budgets import AIBudgetExceeded, AIBudgetUnavailable, reserve_ai_usage
from app.ai.context import ai_request_context
from app.ai.llm import is_llm_configured
from app.schemas.learning_path import (
    LearningPathCreate,
    LearningPathDraft,
    LearningPathDraftRequest,
    LearningPathRead,
    LearningPathUpdate,
)
from app.services import learning_paths as path_service
from app.services.learning_path_nl import draft_to_dict, maybe_enrich_draft, parse_path_request

router = APIRouter(prefix="/learning-paths", tags=["learning-paths"])


@router.get("", response_model=list[LearningPathRead])
def list_learning_paths(
    include_archived: bool = Query(default=False),
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    path_service.backfill_paths_for_user(db, user=user)
    return [path_service.to_read(p) for p in path_service.list_paths(db, user=user, include_archived=include_archived)]


@router.post("/draft-from-nl", response_model=LearningPathDraft)
def draft_learning_path_from_nl(
    payload: LearningPathDraftRequest,
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    draft = parse_path_request(payload.message)
    if is_llm_configured():
        try:
            reserve_ai_usage(
                db,
                user_id=user.id,
                endpoint="/learning-paths/draft-from-nl",
                capability="curriculum",
                plan="free",
            )
        except AIBudgetExceeded as exc:
            raise HTTPException(status_code=429, detail=exc.detail) from exc
        except AIBudgetUnavailable as exc:
            raise HTTPException(status_code=503, detail=exc.detail) from exc
        with ai_request_context(
            user_id=user.id,
            db=db,
            endpoint="/learning-paths/draft-from-nl",
            capability="curriculum",
        ):
            draft = maybe_enrich_draft(draft, payload.message)
    return LearningPathDraft.model_validate(draft_to_dict(draft))


@router.post("", response_model=LearningPathRead)
def create_learning_path(
    payload: LearningPathCreate,
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    # SF-LP-006: creating a path never enrolls or purchases an external course.
    return path_service.to_read(path_service.create_path(db, user=user, data=payload))


@router.get("/{path_id}", response_model=LearningPathRead)
def get_learning_path(
    path_id: UUID,
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    path = path_service.get_path(db, user=user, path_id=path_id)
    if not path:
        raise HTTPException(status_code=404, detail="Learning path not found")
    return path_service.to_read(path)


@router.patch("/{path_id}", response_model=LearningPathRead)
def update_learning_path(
    path_id: UUID,
    payload: LearningPathUpdate,
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    path = path_service.get_path(db, user=user, path_id=path_id)
    if not path:
        raise HTTPException(status_code=404, detail="Learning path not found")
    try:
        return path_service.to_read(path_service.update_path(db, path=path, data=payload))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/{path_id}/archive", response_model=LearningPathRead)
def archive_learning_path(
    path_id: UUID,
    db: Session = Depends(get_db_from_request),
    user=Depends(get_current_user),
):
    path = path_service.get_path(db, user=user, path_id=path_id)
    if not path:
        raise HTTPException(status_code=404, detail="Learning path not found")
    path.status = "archived"
    db.add(path)
    db.commit()
    db.refresh(path)
    return path_service.to_read(path)
