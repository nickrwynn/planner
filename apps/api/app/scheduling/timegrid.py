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
        local_end = (slot_start + slot_delta).astimezone(tz)
        end_minutes = local_end.hour * 60 + local_end.minute
        if local_end.date() != local.date() and end_minutes == 0:
            end_minutes = 24 * 60
        if not in_sleep:
            probe = minutes_from_midnight
            while probe < end_minutes:
                if sleep_start < sleep_end:
                    if sleep_start <= probe < sleep_end:
                        in_sleep = True
                        break
                else:
                    if probe >= sleep_start or probe < sleep_end:
                        in_sleep = True
                        break
                probe += 1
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


def availability_allowed_slots(problem: SchedulingProblem, slots: list[datetime]) -> set[int] | None:
    if not problem.availability:
        return None
    allowed: set[int] = set()
    for window in problem.availability:
        allowed.update(interval_slot_indexes(slots, window.start, window.end, problem.slot_minutes))
        if window.kind == "availability" and getattr(window, "recurrence", None):
            pass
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
