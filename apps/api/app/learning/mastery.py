"""Transparent mastery rules. Not BKT. Not an objective probability of knowledge."""

from __future__ import annotations

from typing import Any

NON_COMPETENCE_OUTCOMES = {"skipped", "abandoned", "failed", "incomplete"}
ASSISTED = {"assisted", "hint", "guided", "demonstration"}


def estimate_mastery(events: list[dict[str, Any]]) -> dict[str, Any]:
    independent = 0
    assisted = 0
    failed = 0
    transfer = 0
    ignored = 0
    dimensions = {
        "recognition": 0,
        "recall": 0,
        "comprehension": 0,
        "application": 0,
        "reasoning": 0,
        "transfer": 0,
        "physical_execution": 0,
    }
    for event in events:
        outcome = str(event.get("outcome") or "").lower()
        etype = str(event.get("event_type") or "")
        assistance = str(event.get("assistance_level") or "").lower()
        if outcome in {"skipped", "abandoned", "incomplete"} or etype in {"activity_skipped", "activity_abandoned"}:
            ignored += 1
            continue
        success_outcome = outcome in {"passed", "success", "completed_independent"}
        failed_event = outcome == "failed" or (etype == "assessment_failed" and not success_outcome)
        if failed_event:
            ignored += 1
            failed += 1
            continue
        success = success_outcome or etype in {
            "assessment_passed",
            "concept_demonstrated",
        }
        if not success:
            continue
        dim = str((event.get("evidence_json") or {}).get("dimension") or "comprehension")
        if dim in dimensions:
            dimensions[dim] += 1
        if etype == "transfer" or dim == "transfer":
            transfer += 1
        if assistance in ASSISTED:
            assisted += 1
        else:
            independent += 1

    evidence = independent + assisted + failed
    # Rule score in [0,1] from independent successes; assisted counts half; failures reduce.
    raw = independent + 0.5 * assisted - 0.5 * failed
    mastery = 0.0 if evidence == 0 else max(0.0, min(1.0, raw / max(3.0, float(evidence))))
    uncertainty = 1.0 if evidence < 3 else max(0.15, 1.0 / evidence)
    explanation = (
        f"Mastery rule uses {independent} independent successes, {assisted} assisted successes "
        f"(half weight), and {failed} failures. Ignored {ignored} skipped/abandoned/failed-as-noncompetence "
        f"events. This is an explainable rule score, not a calibrated probability of knowledge."
    )
    return {
        "mastery": round(mastery, 4),
        "independent_successes": independent,
        "assisted_successes": assisted,
        "failed": failed,
        "transfer_successes": transfer,
        "uncertainty": round(uncertainty, 4),
        "dimensions": dimensions,
        "explanation": explanation,
        "calibrated_probability": False,
    }
