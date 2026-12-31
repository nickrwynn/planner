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


def expand_recurrence(interval: Interval, horizon_start: datetime, horizon_end: datetime, rule: str | None) -> list[Interval]:
    if not rule:
        return [interval]
    text = rule.upper()
    start = ensure_utc(interval.start)
    end = ensure_utc(interval.end)
    duration = end - start
    step = None
    if "FREQ=DAILY" in text:
        step = timedelta(days=1)
    elif "FREQ=WEEKLY" in text:
        step = timedelta(days=7)
    if step is None:
        return [interval]
    out: list[Interval] = []
    cursor = start
    guard = 0
    while cursor < ensure_utc(horizon_end) and guard < 400:
        occ_end = cursor + duration
        if occ_end > ensure_utc(horizon_start) and cursor < ensure_utc(horizon_end):
            out.append(
                Interval(
                    start=cursor,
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
        cursor += step
        guard += 1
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
