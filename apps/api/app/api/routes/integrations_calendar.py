from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_from_request
from app.services.ical_import import extract_syllabus_draft, grade_forecast, host_allowed, import_ics_for_user

router = APIRouter(tags=["integrations"])


class IcsImportRequest(BaseModel):
    ics_text: str | None = None
    feed_url: str | None = None
    source: str = "canvas_ical"


class SyllabusExtractRequest(BaseModel):
    text: str = Field(min_length=1)


class SyllabusApproveRequest(BaseModel):
    draft: dict
    approved: bool = False


class GradeForecastRequest(BaseModel):
    scores: list[dict] = Field(default_factory=list)
    target_pct: float | None = None


@router.post("/integrations/calendar/ics")
def import_ics(payload: IcsImportRequest, db: Session = Depends(get_db_from_request), user=Depends(get_current_user)):
    ics_text = payload.ics_text
    if payload.feed_url:
        if not host_allowed(payload.feed_url):
            raise HTTPException(status_code=400, detail="Feed URL must be HTTPS on an allowlisted Canvas host")
        raise HTTPException(
            status_code=400,
            detail="Live feed fetch is disabled in this package; paste the ICS body from the Canvas calendar feed.",
        )
    if not ics_text:
        raise HTTPException(status_code=400, detail="ics_text is required")
    return import_ics_for_user(db, user=user, ics_text=ics_text, source=payload.source or "canvas_ical")


@router.post("/learning/syllabus/extract")
def syllabus_extract(payload: SyllabusExtractRequest, user=Depends(get_current_user)):
    _ = user
    return extract_syllabus_draft(payload.text)


@router.post("/learning/syllabus/approve")
def syllabus_approve(payload: SyllabusApproveRequest, user=Depends(get_current_user)):
    _ = user
    if not payload.approved:
        return {"authoritative": False, "status": "draft", "reason": "User review is required"}
    draft = dict(payload.draft or {})
    draft["status"] = "approved"
    draft["authoritative"] = True
    return draft


@router.post("/courses/grade-forecast")
def forecast(payload: GradeForecastRequest, user=Depends(get_current_user)):
    _ = user
    return grade_forecast(scores=payload.scores, target_pct=payload.target_pct)
