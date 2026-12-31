from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.scheduling.types import Interval, SchedulingProblem


def ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def load_tz(name: str) -> ZoneInfo:
    try:
        return ZoneInfo(name or "UTC")
    except ZoneInfoNotFoundError as exc:
        raise ValueError(f"Unknown timezone: {name}") from exc


def parse_hhmm(value: str) -> tuple[int, int]:
    parts = (value or "23:00").split(":")
    if len(parts) != 2:
        raise ValueError("sleep_start_local must be HH:MM")
    hour, minute = int(parts[0]), int(parts[1])
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError("sleep_start_local must be HH:MM")
    return hour, minute


def ceil_slots(minutes: int, slot_minutes: int) -> int:
    if minutes <= 0:
        return 0
    return (minutes + slot_minutes - 1) // slot_minutes


def overlaps(a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime) -> bool:
    return a_start < b_end and b_start < a_end


def expand_busy(interval: Interval) -> tuple[datetime, datetime]:
    start = ensure_utc(interval.start) - timedelta(minutes=max(0, interval.setup_minutes))
    end = ensure_utc(interval.end) + timedelta(
        minutes=max(0, interval.travel_minutes) + max(0, interval.recovery_minutes)
    )
    return start, end


def build_slots(problem: SchedulingProblem) -> list[datetime]:
    start = ensure_utc(problem.horizon_start)
    end = ensure_utc(problem.horizon_end)
    if end <= start:
        raise ValueError("horizon_end must be after horizon_start")
    slot = timedelta(minutes=problem.slot_minutes)
    slots: list[datetime] = []
    cursor = start
    # Align to slot grid from horizon start.
    while cursor + slot <= end:
        slots.append(cursor)
        cursor += slot
    if not slots:
        raise ValueError("horizon is shorter than one slot")
    return slots


def sleep_blocked_slots(problem: SchedulingProblem, slots: list[datetime]) -> set[int]:
    tz = load_tz(problem.timezone)
    sleep_h, sleep_m = parse_hhmm(problem.sleep_start_local)
    sleep_minutes = max(0, int(problem.min_sleep_minutes))
    if sleep_minutes <= 0:
        return set()
    blocked: set[int] = set()
    slot_delta = timedelta(minutes=problem.slot_minutes)
    for idx, slot_start in enumerate(slots):
        local = slot_start.astimezone(tz)
        minutes_from_midnight = local.hour * 60 + local.minute
        sleep_start = sleep_h * 60 + sleep_m
        sleep_end = (sleep_start + sleep_minutes) % (24 * 60)
        in_sleep = False
        if sleep_start < sleep_end:
            in_sleep = sleep_start <= minutes_from_midnight < sleep_end
        else:
            in_sleep = minutes_from_midnight >= sleep_start or minutes_from_midnight < sleep_end
        # Also treat a slot that overlaps the sleep window as blocked.
        if not in_sleep:
            probe_dt = local
            slot_end_local = (slot_start + slot_delta).astimezone(tz)
            while probe_dt < slot_end_local:
                probe = probe_dt.hour * 60 + probe_dt.minute
                if sleep_start < sleep_end:
                    if sleep_start <= probe < sleep_end:
                        in_sleep = True
                        break
                else:
                    if probe >= sleep_start or probe < sleep_end:
                        in_sleep = True
                        break
                probe_dt += timedelta(minutes=1)
        if in_sleep:
            blocked.add(idx)
    return blocked


def interval_slot_indexes(
    slots: list[datetime],
    start: datetime,
    end: datetime,
    slot_minutes: int,
) -> list[int]:
    start_u = ensure_utc(start)
    end_u = ensure_utc(end)
    slot_delta = timedelta(minutes=slot_minutes)
    hits: list[int] = []
    for idx, slot_start in enumerate(slots):
        slot_end = slot_start + slot_delta
        if overlaps(slot_start, slot_end, start_u, end_u):
            hits.append(idx)
    return hits


def contained_slot_indexes(
    slots: list[datetime],
    start: datetime,
    end: datetime,
    slot_minutes: int,
) -> list[int]:
    start_u = ensure_utc(start)
    end_u = ensure_utc(end)
    slot_delta = timedelta(minutes=slot_minutes)
    hits: list[int] = []
    for idx, slot_start in enumerate(slots):
        slot_end = slot_start + slot_delta
        if slot_start >= start_u and slot_end <= end_u:
            hits.append(idx)
    return hits


_WEEKDAYS = {"MO": 0, "TU": 1, "WE": 2, "TH": 3, "FR": 4, "SA": 5, "SU": 6}


def _parse_rrule(rule: str) -> dict[str, str]:
    parts: dict[str, str] = {}
    for item in rule.replace("RRULE:", "").split(";"):
        if "=" not in item:
            continue
        key, value = item.split("=", 1)
        parts[key.strip().upper()] = value.strip()
    return parts


def _parse_until(value: str) -> datetime | None:
    raw = value.strip()
    try:
        if raw.endswith("Z"):
            return datetime.strptime(raw, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
        if "T" in raw:
            return datetime.strptime(raw[:15], "%Y%m%dT%H%M%S").replace(tzinfo=timezone.utc)
        return datetime.strptime(raw[:8], "%Y%m%d").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def expand_recurrence(
    interval: Interval,
    horizon_start: datetime,
    horizon_end: datetime,
    rule: str | None,
    tz_name: str = "UTC",
) -> list[Interval]:
    if not rule:
        return [interval]
    parts = _parse_rrule(rule.upper())
    freq = parts.get("FREQ")
    if freq not in {"DAILY", "WEEKLY"}:
        return [interval]
    tz = load_tz(tz_name)
    start_local = ensure_utc(interval.start).astimezone(tz)
    duration = ensure_utc(interval.end) - ensure_utc(interval.start)
    interval_n = max(1, int(parts.get("INTERVAL") or 1))
    count = int(parts["COUNT"]) if parts.get("COUNT") else None
    until = _parse_until(parts["UNTIL"]) if parts.get("UNTIL") else None
    bydays = [_WEEKDAYS[token] for token in (parts.get("BYDAY") or "").split(",") if token in _WEEKDAYS]
    horizon_end_utc = ensure_utc(horizon_end)
    horizon_start_utc = ensure_utc(horizon_start)
    out: list[Interval] = []
    emitted = 0
    guard = 0
    cursor_local = start_local
    while guard < 4000:
        guard += 1
        occ_start = cursor_local.astimezone(timezone.utc)
        if occ_start >= horizon_end_utc:
            break
        if until is not None and occ_start > until:
            break
        if freq == "WEEKLY":
            weekday_ok = cursor_local.weekday() in bydays if bydays else cursor_local.weekday() == start_local.weekday()
        else:
            weekday_ok = True
        if weekday_ok:
            occ_end = occ_start + duration
            if occ_end > horizon_start_utc and occ_start < horizon_end_utc:
                out.append(
                    Interval(
                        start=occ_start,
                        end=occ_end,
                        title=interval.title,
                        block_id=interval.block_id,
                        task_id=interval.task_id,
                        locked=interval.locked,
                        completed=interval.completed,
                        kind=interval.kind,
                        travel_minutes=interval.travel_minutes,
                        setup_minutes=interval.setup_minutes,
                        recovery_minutes=interval.recovery_minutes,
                    )
                )
            emitted += 1
            if count is not None and emitted >= count:
                break
        if freq == "DAILY":
            cursor_local = (cursor_local + timedelta(days=interval_n)).replace(
                hour=start_local.hour, minute=start_local.minute, second=start_local.second, microsecond=0
            )
        else:
            cursor_local = cursor_local + timedelta(days=1)
            if cursor_local.weekday() == start_local.weekday() and interval_n > 1:
                cursor_local = cursor_local + timedelta(days=7 * (interval_n - 1))
            cursor_local = cursor_local.replace(
                hour=start_local.hour, minute=start_local.minute, second=start_local.second, microsecond=0
            )
    return out or [interval]


def availability_allowed_slots(problem: SchedulingProblem, slots: list[datetime]) -> set[int] | None:
    if not problem.availability:
        return None
    allowed: set[int] = set()
    for window in problem.availability:
        allowed.update(contained_slot_indexes(slots, window.start, window.end, problem.slot_minutes))
    return allowed


def busy_slot_indexes(problem: SchedulingProblem, slots: list[datetime], extra: list[Interval] | None = None) -> set[int]:
    busy: set[int] = set()
    items = list(problem.fixed)
    if extra:
        items.extend(extra)
    for item in items:
        start, end = expand_busy(item)
        busy.update(interval_slot_indexes(slots, start, end, problem.slot_minutes))
    return busy
