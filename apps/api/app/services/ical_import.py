from __future__ import annotations

import re
from datetime import datetime, timezone
from urllib.parse import urlparse

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.calendar import CalendarBlock
from app.models.task import Task
from app.models.user import User
from app.services.calendar import bump_version

ALLOWED_FETCH_HOST_SUFFIXES = (
    "canvas.tamu.edu",
    "instructure.com",
)


def _parse_ics_datetime(value: str) -> datetime | None:
    raw = value.strip()
    if raw.endswith("Z"):
        raw = raw[:-1]
        fmt = "%Y%m%dT%H%M%S" if "T" in raw else "%Y%m%d"
        try:
            return datetime.strptime(raw, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            return None
    try:
        if "T" in raw:
            return datetime.strptime(raw[:15], "%Y%m%dT%H%M%S").replace(tzinfo=timezone.utc)
        return datetime.strptime(raw[:8], "%Y%m%d").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def parse_ics(text: str) -> list[dict]:
    events: list[dict] = []
    current: dict | None = None
    for raw_line in (text or "").splitlines():
        line = raw_line.strip()
        if line == "BEGIN:VEVENT":
            current = {}
            continue
        if line == "END:VEVENT":
            if current and current.get("uid") and current.get("title"):
                events.append(current)
            current = None
            continue
        if current is None or ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.split(";", 1)[0].upper()
        if key == "UID":
            current["uid"] = value.strip()
        elif key == "SUMMARY":
            current["title"] = value.strip()
        elif key == "DTSTART":
            current["start_at"] = _parse_ics_datetime(value)
        elif key == "DTEND":
            current["end_at"] = _parse_ics_datetime(value)
        elif key == "DUE":
            current["due_at"] = _parse_ics_datetime(value)
    return events


def host_allowed(url: str) -> bool:
    parsed = urlparse(url)
    if parsed.scheme != "https":
        return False
    host = (parsed.hostname or "").lower()
    return any(host == suffix or host.endswith("." + suffix) for suffix in ALLOWED_FETCH_HOST_SUFFIXES)


def import_ics_for_user(db: Session, *, user: User, ics_text: str, source: str = "ics") -> dict:
    parsed = parse_ics(ics_text)
    created_tasks = 0
    created_blocks = 0
    skipped = 0
    for event in parsed:
        uid = event["uid"]
        existing_task = db.execute(
            select(Task).where(Task.user_id == user.id, Task.source_type == source, Task.source_ref == uid)
        ).scalar_one_or_none()
        existing_block = db.execute(
            select(CalendarBlock).where(
                CalendarBlock.user_id == user.id,
                CalendarBlock.external_calendar_id == source,
                CalendarBlock.external_event_id == uid,
            )
        ).scalar_one_or_none()
        if existing_task or existing_block:
            skipped += 1
            continue
        start = event.get("start_at")
        end = event.get("end_at")
        due = event.get("due_at") or start
        if start and end and end > start:
            db.add(
                CalendarBlock(
                    user_id=user.id,
                    kind="event",
                    title=event["title"][:300],
                    start_at=start,
                    end_at=end,
                    locked=True,
                    source=source,
                    external_calendar_id=source,
                    external_event_id=uid,
                )
            )
            created_blocks += 1
        else:
            db.add(
                Task(
                    user_id=user.id,
                    title=event["title"][:300],
                    due_at=due,
                    source_type=source,
                    source_ref=uid,
                    task_type="assignment",
                )
            )
            created_tasks += 1
    db.commit()
    if created_tasks or created_blocks:
        bump_version(db, user=user, reason="ics_import")
    return {
        "parsed": len(parsed),
        "created_tasks": created_tasks,
        "created_blocks": created_blocks,
        "skipped_duplicates": skipped,
        "external_writes": False,
    }


_DATE_RE = re.compile(
    r"(exam|midterm|final|quiz|homework|assignment|due)[^\n]{0,80}?(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}(?:/\d{2,4})?)",
    re.I,
)


def extract_syllabus_draft(text: str) -> dict:
    items = []
    for match in _DATE_RE.finditer(text or ""):
        items.append(
            {
                "kind": match.group(1).lower(),
                "date_text": match.group(2),
                "excerpt": match.group(0)[:200],
                "confidence": 0.55,
            }
        )
    weights = []
    for match in re.finditer(r"([A-Za-z][A-Za-z ]{2,40})\s+(\d{1,3})\s*%", text or ""):
        weights.append({"label": match.group(1).strip(), "weight_pct": int(match.group(2)), "confidence": 0.5})
    return {
        "status": "draft",
        "authoritative": False,
        "items": items,
        "grading_weights": weights,
        "assumptions": ["Extraction is heuristic and must be reviewed before calendar or curriculum use."],
    }


def grade_forecast(*, scores: list[dict], target_pct: float | None = None) -> dict:
    known = [s for s in scores if s.get("score") is not None and s.get("weight") is not None]
    if not known:
        return {
            "available": False,
            "reason": "Grade forecasting requires actual grading data. Completion is not a grade.",
            "completion_is_not_grade": True,
        }
    weight_sum = sum(float(s["weight"]) for s in known)
    if weight_sum <= 0:
        return {"available": False, "reason": "Weights must be positive", "completion_is_not_grade": True}
    current = sum(float(s["score"]) * float(s["weight"]) for s in known) / weight_sum
    result = {
        "available": True,
        "current_weighted_pct": round(current, 2),
        "known_weight": weight_sum,
        "assumptions": ["Unknown scores are omitted rather than treated as zero."],
        "guaranteed_outcome": False,
        "completion_is_not_grade": True,
    }
    if target_pct is not None:
        result["target_pct"] = target_pct
        result["scenario_note"] = "Required future scores are estimates, not guarantees."
    return result
