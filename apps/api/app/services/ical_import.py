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
        r"P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?",
        (value or "").strip().upper(),
    )
    if not match:
        return None
    weeks, days, hours, minutes, seconds = (int(part or 0) for part in match.groups())
    delta = timedelta(weeks=weeks, days=days, hours=hours, minutes=minutes, seconds=seconds)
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
            cancelled = str(current.get("status") or "") == "CANCELLED" if current else False
            if current and current.get("uid") and (current.get("title") or cancelled):
                if current.get("start_at") and not current.get("end_at") and current.get("duration"):
                    current["end_at"] = current["start_at"] + current["duration"]
                elif current.get("all_day") and current.get("start_at") and not current.get("end_at"):
                    current["end_at"] = current["start_at"] + timedelta(days=1)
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
        elif key == "STATUS":
            current["status"] = value.strip().upper()
        elif key == "EXDATE":
            for part in value.split(","):
                parsed_ex = _parse_ics_datetime(part, params, default_tz)
                if parsed_ex:
                    current.setdefault("exdates", []).append(parsed_ex)
        elif key == "RECURRENCE-ID":
            current["recurrence_id"] = _parse_ics_datetime(value, params, default_tz)
        elif key == "TZID" and "tzid" not in current:
            current["tzid"] = value.strip()
        if key in {"DTSTART", "DTEND", "DUE"} and params.get("TZID"):
            current["tzid"] = params.get("TZID")
    return events


def _safe_tz_name(name: str | None, fallback: str) -> str:
    candidate = name or fallback or "UTC"
    try:
        ZoneInfo(candidate)
        return candidate
    except ZoneInfoNotFoundError:
        return "UTC"


def _rrule_parts(rule: str | None) -> dict[str, str]:
    parts: dict[str, str] = {}
    for item in str(rule or "").upper().split(";"):
        if "=" in item:
            key, value = item.split("=", 1)
            parts[key] = value
    return parts


_WEEKDAYS = {"MO": 0, "TU": 1, "WE": 2, "TH": 3, "FR": 4, "SA": 5, "SU": 6}


def _month_starts(local: datetime, year: int, month: int, parts: dict[str, str]) -> list[datetime]:
    byday = parts.get("BYDAY")
    bymonthday = parts.get("BYMONTHDAY")
    if bymonthday and bymonthday.lstrip("-").isdigit():
        day = int(bymonthday)
        try:
            if day < 0:
                if month == 12:
                    last = local.replace(year=year + 1, month=1, day=1) - timedelta(days=1)
                else:
                    last = local.replace(year=year, month=month + 1, day=1) - timedelta(days=1)
                return [last.replace(day=last.day + day + 1)]
            return [local.replace(year=year, month=month, day=day)]
        except ValueError:
            return []
    if byday:
        matches = []
        cursor = local.replace(year=year, month=month, day=1)
        while cursor.month == month:
            matches.append(cursor)
            cursor += timedelta(days=1)
        chosen = []
        for token in byday.split(","):
            token = token.strip()
            weekday = _WEEKDAYS.get(token[-2:])
            if weekday is None:
                continue
            days = [item for item in matches if item.weekday() == weekday]
            prefix = token[:-2]
            if prefix and prefix.lstrip("-").isdigit():
                index = int(prefix)
                if index < 0:
                    index = len(days) + index
                else:
                    index -= 1
                if 0 <= index < len(days):
                    chosen.append(days[index])
            else:
                chosen.extend(days)
        return chosen
    try:
        return [local.replace(year=year, month=month)]
    except ValueError:
        return []


def _expand_monthly(event: dict, tz_name: str, horizon_end: datetime) -> list[dict]:
    start = event["start_at"]
    end = event["end_at"]
    duration = end - start
    tz = _tz(tz_name, "UTC")
    local = start.astimezone(tz)
    parts = _rrule_parts(event.get("rrule"))
    interval = max(1, int(parts["INTERVAL"])) if parts.get("INTERVAL", "").isdigit() else 1
    count = int(parts["COUNT"]) if parts.get("COUNT", "").isdigit() else None
    until = None
    if parts.get("UNTIL"):
        until = _parse_ics_datetime(parts["UNTIL"], {}, "UTC")
    out = []
    year, month = local.year, local.month
    emitted = 0
    for _ in range(240):
        for occ_local in _month_starts(local, year, month, parts):
            occ_start = occ_local.astimezone(timezone.utc)
            if occ_start < start:
                continue
            if occ_start >= horizon_end or (until is not None and occ_start > until):
                return out
            item = dict(event)
            item["start_at"] = occ_start
            item["end_at"] = occ_start + duration
            item["occurrence_id"] = f"{event['uid']}:{occ_start.isoformat()}"
            out.append(item)
            emitted += 1
            if count is not None and emitted >= count:
                return out
        month += interval
        while month > 12:
            month -= 12
            year += 1
        probe = local.replace(year=year, month=month, day=1)
        if probe.astimezone(timezone.utc) >= horizon_end:
            break
    return out


def _expand_yearly(event: dict, tz_name: str) -> list[dict]:
    start = event["start_at"]
    end = event["end_at"]
    duration = end - start
    tz = _tz(tz_name, "UTC")
    local = start.astimezone(tz)
    out = []
    count = 5
    for part in str(event.get("rrule") or "").upper().split(";"):
        if part.startswith("COUNT="):
            try:
                count = max(1, min(5, int(part.split("=", 1)[1])))
            except ValueError:
                count = 5
    for offset in range(count):
        try:
            occ_local = local.replace(year=local.year + offset)
        except ValueError:
            continue
        occ_start = occ_local.astimezone(timezone.utc)
        item = dict(event)
        item["start_at"] = occ_start
        item["end_at"] = occ_start + duration
        item["occurrence_id"] = f"{event['uid']}:{occ_start.isoformat()}"
        out.append(item)
    return out


def _expand_event(event: dict, default_tz: str) -> list[dict]:
    start = event.get("start_at")
    end = event.get("end_at")
    rule = event.get("rrule")
    if not rule or not start or not end or end <= start:
        return [event]
    from app.scheduling.timegrid import expand_recurrence
    from app.scheduling.types import Interval

    tz_name = _safe_tz_name(event.get("tzid"), default_tz)
    now = datetime.now(timezone.utc)
    horizon_end = max(start, now) + timedelta(days=120)
    try:
        if "FREQ=MONTHLY" in rule.upper():
            expanded = _expand_monthly(event, tz_name, horizon_end)
        elif "FREQ=YEARLY" in rule.upper():
            expanded = _expand_yearly(event, tz_name)
        else:
            occurrences = expand_recurrence(
                Interval(start=start, end=end, title=event["title"], kind="event"),
                start,
                horizon_end,
                rule,
                tz_name=tz_name,
            )
            expanded = []
            for occ in occurrences:
                item = dict(event)
                item["start_at"] = occ.start
                item["end_at"] = occ.end
                item["occurrence_id"] = f"{event['uid']}:{occ.start.isoformat()}"
                expanded.append(item)
    except (ValueError, OverflowError):
        return []
    excluded = {ensure for ensure in (event.get("exdates") or []) if ensure}
    until = None
    until_raw = _rrule_parts(rule).get("UNTIL")
    if until_raw:
        until = _parse_ics_datetime(until_raw, {}, "UTC")
    kept = []
    for item in expanded:
        start_at = item.get("start_at")
        if until is not None and start_at and start_at > until:
            continue
        if any(ex and start_at and abs((start_at - ex).total_seconds()) < 60 for ex in excluded):
            continue
        kept.append(item)
    return kept


def host_allowed(url: str) -> bool:
    parsed = urlparse(url)
    if parsed.scheme != "https":
        return False
    host = (parsed.hostname or "").lower()
    return any(host == suffix or host.endswith("." + suffix) for suffix in ALLOWED_FETCH_HOST_SUFFIXES)


def _assignment_like(event: dict) -> bool:
    title = str(event.get("title") or "").lower()
    if event.get("due_at"):
        return True
    if event.get("all_day") and any(word in title for word in ("assignment", "homework", "quiz", "exam", "due", "problem")):
        return True
    start = event.get("start_at")
    end = event.get("end_at")
    return False


def _date_only_due(event: dict, default_tz: str) -> datetime | None:
    if event.get("due_at"):
        return event["due_at"]
    start = event.get("start_at")
    if not start:
        return None
    if not event.get("all_day"):
        return start
    tz = _tz(event.get("tzid"), default_tz)
    local = start.astimezone(tz)
    due_local = local.replace(hour=23, minute=59, second=0, microsecond=0)
    return due_local.astimezone(timezone.utc)


def _canvas_assignment_match(db: Session, *, user: User, uid: str) -> Task | None:
    canvas_tasks = list(
        db.execute(select(Task).where(Task.user_id == user.id, Task.source_type == "canvas")).scalars()
    )
    for task in canvas_tasks:
        ref = str(task.source_ref or "")
        if not ref:
            continue
        if ref == uid:
            return task
        match = re.search(r"assignment[-_]?(\d+)", uid, re.I)
        if match and match.group(1) == ref:
            return task
    return None


def _delete_source_rows(db: Session, *, user: User, source: str, uid: str, prefix: bool = False) -> bool:
    removed = False
    task_query = select(Task).where(Task.user_id == user.id, Task.source_type == source)
    block_query = select(CalendarBlock).where(
        CalendarBlock.user_id == user.id, CalendarBlock.external_calendar_id == source
    )
    if prefix:
        task_query = task_query.where((Task.source_ref == uid) | Task.source_ref.startswith(f"{uid}:"))
        block_query = block_query.where(
            (CalendarBlock.external_event_id == uid) | CalendarBlock.external_event_id.startswith(f"{uid}:")
        )
    else:
        task_query = task_query.where(Task.source_ref == uid)
        block_query = block_query.where(CalendarBlock.external_event_id == uid)
    for task in list(db.execute(task_query).scalars()):
        db.delete(task)
        removed = True
    for block in list(db.execute(block_query).scalars()):
        db.delete(block)
        removed = True
    return removed


def import_ics_for_user(db: Session, *, user: User, ics_text: str, source: str = "ics") -> dict:
    state = get_or_create_state(db, user=user)
    source = (source or "ics")[:40]
    tz_name = _safe_tz_name(state.timezone, "UTC")
    parsed = parse_ics(ics_text, default_tz=tz_name)
    created_tasks = 0
    created_blocks = 0
    updated = 0
    skipped = 0
    seen: set[str] = set()
    overrides = {
        (event.get("uid"), event.get("recurrence_id"))
        for event in parsed
        if event.get("recurrence_id") and event.get("uid")
    }
    for raw in parsed:
        if str(raw.get("status") or "") == "CANCELLED":
            cancel_uid = str(raw.get("uid") or "")[:200]
            series_cancel = not raw.get("recurrence_id")
            if raw.get("recurrence_id"):
                cancel_uid = f"{raw['uid']}:{raw['recurrence_id'].isoformat()}"[:200]
            removed = _delete_source_rows(db, user=user, source=source, uid=cancel_uid, prefix=series_cancel)
            if removed:
                updated += 1
            else:
                skipped += 1
            continue
        for event in _expand_event(raw, tz_name):
            if event.get("recurrence_id"):
                uid = f"{event['uid']}:{event['recurrence_id'].isoformat()}"[:200]
            else:
                uid = str(event.get("occurrence_id") or event["uid"])[:200]
            if uid in seen:
                skipped += 1
                continue
            seen.add(uid)
            if event.get("recurrence_id") is None and (event.get("uid"), event.get("start_at")) in overrides:
                skipped += 1
                continue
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
            canvas_task = _canvas_assignment_match(db, user=user, uid=event["uid"]) if source.startswith("canvas") else None
            start = event.get("start_at")
            end = event.get("end_at")
            as_task = _assignment_like(event) or not (start and end and end > start)
            due = _date_only_due(event, tz_name) if event.get("all_day") or not end else (event.get("due_at") or start)
            if as_task and existing_block:
                db.delete(existing_block)
                existing_block = None
            if not as_task and existing_task:
                db.delete(existing_task)
                existing_task = None
            if existing_task or canvas_task:
                task = canvas_task or existing_task
                task.title = event["title"][:300]
                date_only = bool(event.get("all_day") and not event.get("due_at"))
                if not (canvas_task and date_only and task.due_at):
                    task.due_at = due
                db.add(task)
                if canvas_task and existing_task and existing_task.id != canvas_task.id:
                    db.delete(existing_task)
                updated += 1
                continue
            if existing_block:
                if start and end and end <= start:
                    skipped += 1
                    continue
                existing_block.title = event["title"][:300]
                if start:
                    existing_block.start_at = start
                if end:
                    existing_block.end_at = end
                db.add(existing_block)
                updated += 1
                continue
            try:
                with db.begin_nested():
                    if not as_task and start and end and end > start:
                        db.add(
                            CalendarBlock(
                                user_id=user.id,
                                kind="event",
                                title=event["title"][:300],
                                start_at=start,
                                end_at=end,
                                locked=True,
                                timezone=tz_name,
                                source=source,
                                external_calendar_id=source[:200],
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
            except Exception:
                skipped += 1
        series_uid = str(raw.get("uid") or "")
        if series_uid and raw.get("rrule"):
            stale_tasks = list(
                db.execute(
                    select(Task).where(
                        Task.user_id == user.id,
                        Task.source_type == source,
                        (Task.source_ref == series_uid) | Task.source_ref.startswith(f"{series_uid}:"),
                    )
                ).scalars()
            )
            stale_blocks = list(
                db.execute(
                    select(CalendarBlock).where(
                        CalendarBlock.user_id == user.id,
                        CalendarBlock.external_calendar_id == source,
                        (CalendarBlock.external_event_id == series_uid)
                        | CalendarBlock.external_event_id.startswith(f"{series_uid}:"),
                    )
                ).scalars()
            )
            for task in stale_tasks:
                if task.source_ref not in seen:
                    db.delete(task)
                    updated += 1
            for block in stale_blocks:
                if block.external_event_id not in seen:
                    db.delete(block)
                    updated += 1
    if created_tasks or created_blocks or updated:
        bump_version(db, user=user, reason="ics_import", commit=False)
    db.commit()
    return {
        "parsed": len(parsed),
        "created_tasks": created_tasks,
        "created_blocks": created_blocks,
        "updated": updated,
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
