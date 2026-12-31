"""Baseline retention R(t)=exp(-Δt/S). FSRS is evaluated later, not forced here."""

from __future__ import annotations

import math
from datetime import datetime, timezone


def retention_estimate(
    *,
    last_review_at: datetime | None,
    stability_hours: float,
    now: datetime | None = None,
    knowledge_kind: str | None = None,
) -> dict:
    now = now or datetime.now(timezone.utc)
    if last_review_at is None:
        return {
            "retention": 0.0,
            "elapsed_hours": None,
            "stability_hours": stability_hours,
            "due": True,
            "model": "exp_decay_baseline",
            "fsrs_evaluated": False,
            "notes": "No review yet. FSRS remains an evaluation candidate, not the production scheduler.",
        }
    if last_review_at.tzinfo is None:
        last_review_at = last_review_at.replace(tzinfo=timezone.utc)
    elapsed_hours = max(0.0, (now - last_review_at).total_seconds() / 3600.0)
    stability = max(1.0, float(stability_hours))
    if knowledge_kind in {"procedural", "motor", "physical"}:
        # Practice skills decay on a slower, separate schedule than flashcards.
        stability *= 1.5
    retention = math.exp(-elapsed_hours / stability)
    return {
        "retention": round(retention, 4),
        "elapsed_hours": round(elapsed_hours, 3),
        "stability_hours": stability,
        "due": retention < 0.85,
        "model": "exp_decay_baseline",
        "fsrs_evaluated": False,
        "notes": "Physical/procedural skills use a longer stability multiplier than declarative items.",
    }


def next_stability(stability_hours: float, *, success: bool, knowledge_kind: str | None = None) -> float:
    stability = max(1.0, float(stability_hours))
    if success:
        stability *= 1.6
    else:
        stability *= 0.6
    if knowledge_kind in {"procedural", "motor", "physical"}:
        stability = max(stability, 12.0)
    return round(stability, 3)
