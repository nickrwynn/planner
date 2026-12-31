from __future__ import annotations

from typing import Any


def estimate_duration(observations: list[dict[str, Any]], *, fallback_minutes: int = 60) -> dict[str, Any]:
    actuals = [int(o["actual_minutes"]) for o in observations if o.get("actual_minutes") is not None]
    estimated = [int(o["estimated_minutes"]) for o in observations if o.get("estimated_minutes") is not None]
    if not actuals:
        return {
            "estimated_minutes": fallback_minutes,
            "uncertainty_minutes": max(15, fallback_minutes // 4),
            "buffer_minutes": max(10, fallback_minutes // 5),
            "n": 0,
            "productivity_inferred_from_time": False,
        }
    mean_actual = sum(actuals) / len(actuals)
    spread = (max(actuals) - min(actuals)) if len(actuals) > 1 else mean_actual * 0.25
    return {
        "estimated_minutes": int(round(mean_actual)),
        "uncertainty_minutes": int(round(spread)),
        "buffer_minutes": int(round(max(10, spread * 0.5))),
        "n": len(actuals),
        "mean_estimated_minutes": (sum(estimated) / len(estimated)) if estimated else None,
        "productivity_inferred_from_time": False,
        "notes": "Time spent is not treated as productivity. Users may correct observations.",
    }
