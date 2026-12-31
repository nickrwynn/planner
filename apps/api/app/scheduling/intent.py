"""Deterministic schedule-intent parser. No LLM. SFAI-004/005 baseline."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo


WEEKDAYS = {
    "monday": 0,
    "tuesday": 1,
    "wednesday": 2,
    "thursday": 3,
    "friday": 4,
    "saturday": 5,
    "sunday": 6,
}


@dataclass
class IntentResult:
    raw: str
    tasks: list[dict[str, Any]] = field(default_factory=list)
    events: list[dict[str, Any]] = field(default_factory=list)
    constraints: list[dict[str, Any]] = field(default_factory=list)
    preferences: list[dict[str, Any]] = field(default_factory=list)
    scope: str | None = None
    assumptions: list[str] = field(default_factory=list)
    clarification_needed: bool = False
    clarification_questions: list[str] = field(default_factory=list)
    confidence: float = 0.7

    def as_dict(self) -> dict[str, Any]:
        return {
            "raw": self.raw,
            "tasks": self.tasks,
            "events": self.events,
            "constraints": self.constraints,
            "preferences": self.preferences,
            "scope": self.scope,
            "assumptions": self.assumptions,
            "clarification_needed": self.clarification_needed,
            "clarification_questions": self.clarification_questions,
            "confidence": self.confidence,
            "model": "deterministic-intent-v1",
            "may_commit": False,
            "may_relax_hard_constraints": False,
        }


def _next_weekday(now: datetime, weekday: int) -> datetime:
    days = (weekday - now.weekday()) % 7
    if days == 0:
        days = 7
    target = (now + timedelta(days=days)).replace(hour=17, minute=0, second=0, microsecond=0)
    return target


def _parse_clock(text: str) -> tuple[int, int] | None:
    m = re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b", text, re.I)
    if not m:
        m = re.search(r"\b(\d{1,2}):(\d{2})\b", text)
        if not m:
            return None
        return int(m.group(1)), int(m.group(2))
    hour = int(m.group(1))
    minute = int(m.group(2) or 0)
    ampm = m.group(3).lower()
    if ampm == "pm" and hour != 12:
        hour += 12
    if ampm == "am" and hour == 12:
        hour = 0
    return hour, minute


def parse_intent(text: str, *, now: datetime | None = None, tz_name: str = "UTC") -> IntentResult:
    raw = (text or "").strip()
    result = IntentResult(raw=raw)
    if not raw:
        result.clarification_needed = True
        result.clarification_questions.append("What should I schedule?")
        result.confidence = 0.0
        return result

    tz = ZoneInfo(tz_name or "UTC")
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    local_now = now.astimezone(tz)
    lower = raw.lower()

    if "find a spot" in lower or "without moving" in lower:
        result.scope = "find_a_spot"
    elif "adjust locally" in lower or "nearby" in lower:
        result.scope = "local"
    elif "replan today" in lower or "rest of today" in lower or "clear my evening" in lower:
        result.scope = "today"
    elif "replan this week" in lower or "rest of the week" in lower or "remaining-week" in lower:
        result.scope = "week"
    elif "replan everything" in lower or "generate a new schedule" in lower:
        result.scope = "everything"

    sleep = re.search(r"(\d+(?:\.\d+)?|eight|seven|nine|six)\s*hours?\s+of\s+sleep", lower)
    if sleep:
        word = sleep.group(1)
        hours = {"eight": 8.0, "seven": 7.0, "nine": 9.0, "six": 6.0}.get(word, None)
        if hours is None:
            hours = float(word)
        result.constraints.append({"type": "min_sleep_minutes", "value": int(hours * 60), "hard": True})
        result.assumptions.append(f"Protect {hours:g} hours of sleep as a hard constraint")

    if "saturday afternoon free" in lower or re.search(r"keep saturday afternoon free", lower):
        result.constraints.append({"type": "keep_free", "weekday": "saturday", "window": "afternoon", "hard": True})
        result.assumptions.append("Saturday afternoon stays free")

    workout = re.search(r"work out (\w+|\d+) times this week", lower)
    if workout:
        word = workout.group(1)
        count = {"four": 4, "three": 3, "two": 2, "five": 5}.get(word, None)
        if count is None:
            try:
                count = int(word)
            except ValueError:
                count = 4
                result.assumptions.append("Interpreted workout count as 4")
        result.tasks.append(
            {
                "title": "Workout",
                "remaining_minutes": 45,
                "recurrence": {"count": count, "period": "week"},
                "splittable": False,
            }
        )

    study = re.search(r"study ([a-z0-9 +]+?) (\d+(?:\.\d+)?|six|four|five|three) hours per week", lower)
    if study:
        subject = study.group(1).strip()
        hours_raw = study.group(2)
        hours = {"six": 6.0, "four": 4.0, "five": 5.0, "three": 3.0}.get(hours_raw, None)
        if hours is None:
            hours = float(hours_raw)
        result.tasks.append(
            {
                "title": f"Study {subject}",
                "remaining_minutes": int(hours * 60),
                "recurrence": {"period": "week"},
                "splittable": True,
            }
        )

    if "exam friday" in lower or re.search(r"exam on friday", lower):
        due = _next_weekday(local_now, WEEKDAYS["friday"])
        result.tasks.append({"title": "Exam", "task_type": "exam", "due_at": due.isoformat(), "remaining_minutes": 120})
        result.assumptions.append(f"Exam deadline interpreted as {due.date().isoformat()} 17:00 {tz_name}")
    if "homework due wednesday" in lower or re.search(r"homework due wednesday", lower):
        due = _next_weekday(local_now, WEEKDAYS["wednesday"])
        result.tasks.append(
            {"title": "Homework", "task_type": "assignment", "due_at": due.isoformat(), "remaining_minutes": 90}
        )
        result.assumptions.append(f"Homework deadline interpreted as {due.date().isoformat()} 17:00 {tz_name}")

    if "appointment tomorrow" in lower:
        clock = _parse_clock(lower) or (14, 0)
        start_local = (local_now + timedelta(days=1)).replace(hour=clock[0], minute=clock[1], second=0, microsecond=0)
        end_local = start_local + timedelta(hours=1)
        result.events.append(
            {
                "title": "Appointment",
                "start_at": start_local.astimezone(timezone.utc).isoformat(),
                "end_at": end_local.astimezone(timezone.utc).isoformat(),
                "locked": True,
            }
        )
        if _parse_clock(lower) is None:
            result.assumptions.append("Appointment time defaulted to 2 PM because none was parsed")

    if "twice as long" in lower:
        result.preferences.append({"type": "duration_multiplier", "value": 2.0})
        result.assumptions.append("Remaining effort doubled for the referenced assignment")

    if "didn't finish today's work" in lower or "did not finish today's work" in lower:
        result.scope = result.scope or "today"
        result.preferences.append({"type": "carry_unfinished", "value": True})
        result.assumptions.append("Unfinished work stays open and is not marked complete")

    if "more time for personal projects" in lower:
        result.preferences.append({"type": "prefer_personal", "value": True})

    if "finish everything by thursday" in lower:
        due = _next_weekday(local_now, WEEKDAYS["thursday"])
        result.constraints.append({"type": "horizon_deadline", "due_at": due.isoformat(), "hard": True})

    if "friday" in lower and "exam" not in lower and "homework" not in lower and not result.events:
        # Ambiguous bare weekday mention.
        if re.search(r"\bfriday\b", lower) and "due" not in lower:
            result.clarification_needed = True
            result.clarification_questions.append("Does Friday refer to a deadline, an event, or a preferred day?")
            result.confidence = 0.4

    if not result.tasks and not result.events and not result.constraints and not result.scope and not result.preferences:
        result.clarification_needed = True
        result.clarification_questions.append("I could not extract a schedulable task, event, or constraint. Can you add a deadline or duration?")
        result.confidence = 0.2

    return result


def suggest_intent(text: str, *, now: datetime | None = None, tz_name: str = "UTC") -> dict[str, Any]:
    """Narrow intent model: suggest only. Never commits a schedule."""
    parsed = parse_intent(text, now=now, tz_name=tz_name)
    payload = parsed.as_dict()
    payload["suggestion_only"] = True
    return payload
