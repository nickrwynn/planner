from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.calendar import CalendarBlock
from app.models.task import Task
from app.models.user import User
from app.services.calendar import bump_version, get_or_create_state

ALLOWED_FETCH_HOST_SUFFIXES = (
    "canvas.tamu.edu",
    "instructure.com",
)


def _unfold_ics(text: str) -> list[str]:
    lines: list[str] = []
    for raw in (text or "").splitlines():
        if raw.startswith((" ", "\t")) and lines:
            lines[-1] += raw[1:]
        else:
            lines.append(raw.rstrip("\r"))
    return lines


def _tz(name: str | None, fallback: str) -> timezone | ZoneInfo:
    candidate = name or fallback or "UTC"
    try:
        return ZoneInfo(candidate)
    except ZoneInfoNotFoundError:
        return timezone.utc


def _parse_ics_datetime(value: str, params: dict[str, str], default_tz: str, *, date_as_end: bool = False) -> datetime | None:
    raw = value.strip()
    tzid = params.get("TZID")
    try:
        if raw.endswith("Z"):
            body = raw[:-1]
            fmt = "%Y%m%dT%H%M%S" if "T" in body else "%Y%m%d"
            return datetime.strptime(body, fmt).replace(tzinfo=timezone.utc)
        if "T" in raw:
            local = datetime.strptime(raw[:15], "%Y%m%dT%H%M%S")
            return local.replace(tzinfo=_tz(tzid, default_tz)).astimezone(timezone.utc)
        day = datetime.strptime(raw[:8], "%Y%m%d")
        local_tz = _tz(tzid, default_tz)
        if date_as_end:
            local = day.replace(hour=23, minute=59, tzinfo=local_tz)
        else:
            local = day.replace(tzinfo=local_tz)
        return local.astimezone(timezone.utc)
    except ValueError:
        return None


def _parse_duration(value: str) -> timedelta | None:
    match = re.fullmatch(
        r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?",
        (value or "").strip().upper(),
    )
    if not match:
        return None
    days, hours, minutes, seconds = (int(part or 0) for part in match.groups())
    delta = timedelta(days=days, hours=hours, minutes=minutes, seconds=seconds)
    return delta if delta.total_seconds() > 0 else None


def _property(line: str) -> tuple[str, dict[str, str], str] | None:
    if ":" not in line:
        return None
    left, value = line.split(":", 1)
    parts = left.split(";")
    key = parts[0].upper()
    params: dict[str, str] = {}
    for item in parts[1:]:
        if "=" in item:
            pkey, pval = item.split("=", 1)
            params[pkey.upper()] = pval
    return key, params, value


def parse_ics(text: str, *, default_tz: str = "UTC") -> list[dict]:
    events: list[dict] = []
    current: dict | None = None
    for line in _unfold_ics(text):
        if line == "BEGIN:VEVENT":
            current = {}
            continue
        if line == "END:VEVENT":
            if current and current.get("uid") and current.get("title"):
                if current.get("start_at") and not current.get("end_at") and current.get("duration"):
                    current["end_at"] = current["start_at"] + current["duration"]
                events.append(current)
            current = None
            continue
        if current is None:
            continue
        parsed = _property(line)
        if not parsed:
            continue
        key, params, value = parsed
        if key == "UID":
            current["uid"] = value.strip()
        elif key == "SUMMARY":
            current["title"] = value.strip()
        elif key == "DTSTART":
            current["start_at"] = _parse_ics_datetime(value, params, default_tz)
            current["all_day"] = "T" not in value
        elif key == "DTEND":
            current["end_at"] = _parse_ics_datetime(value, params, default_tz)
        elif key == "DUE":
            current["due_at"] = _parse_ics_datetime(value, params, default_tz, date_as_end=True)
        elif key == "DURATION":
            current["duration"] = _parse_duration(value)
        elif key == "RRULE":
            current["rrule"] = value.strip()
    return events


def _expand_event(event: dict, default_tz: str) -> list[dict]:
    start = event.get("start_at")
    end = event.get("end_at")
    rule = event.get("rrule")
    if not rule or not start or not end or end <= start:
        return [event]
    from app.scheduling.timegrid import expand_recurrence
    from app.scheduling.types import Interval

    horizon_end = start + timedelta(days=120)
    occurrences = expand_recurrence(
        Interval(start=start, end=end, title=event["title"], kind="event"),
        start,
        horizon_end,
        rule,
        tz_name=default_tz,
    )
    expanded = []
    for occ in occurrences:
        item = dict(event)
        item["start_at"] = occ.start
        item["end_at"] = occ.end
        item["occurrence_id"] = f"{event['uid']}:{occ.start.isoformat()}"
        expanded.append(item)
    return expanded or [event]


def host_allowed(url: str) -> bool:
    parsed = urlparse(url)
    if parsed.scheme != "https":
        return False
    host = (parsed.hostname or "").lower()
    return any(host == suffix or host.endswith("." + suffix) for suffix in ALLOWED_FETCH_HOST_SUFFIXES)


def import_ics_for_user(db: Session, *, user: User, ics_text: str, source: str = "ics") -> dict:
    state = get_or_create_state(db, user=user)
    parsed = parse_ics(ics_text, default_tz=state.timezone)
    created_tasks = 0
    created_blocks = 0
    skipped = 0
    seen: set[str] = set()
    for raw in parsed:
        for event in _expand_event(raw, state.timezone):
            uid = event.get("occurrence_id") or event["uid"]
            if uid in seen:
                skipped += 1
                continue
            seen.add(uid)
            existing_task = db.execute(
                select(Task).where(Task.user_id == user.id, Task.source_type == source, Task.source_ref == uid)
            ).scalars().first()
            existing_block = db.execute(
                select(CalendarBlock).where(
                    CalendarBlock.user_id == user.id,
                    CalendarBlock.external_calendar_id == source,
                    CalendarBlock.external_event_id == uid,
                )
            ).scalars().first()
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
                        timezone=state.timezone,
                        source=source,
                        external_calendar_id=source,
                        external_event_id=uid,
                    )
                )
                db.flush()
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
                db.flush()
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
