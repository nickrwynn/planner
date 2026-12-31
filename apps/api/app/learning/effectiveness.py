from __future__ import annotations

from collections import defaultdict
from typing import Any


def method_effectiveness(observations: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in observations:
        grouped[str(row.get("method_id") or "unknown")].append(row)
    reports = []
    for method_id, rows in grouped.items():
        n = len(rows)
        completed = [
            r
            for r in rows
            if str(r.get("outcome") or "").lower() not in {"skipped", "abandoned", "failed", "incomplete"}
        ]
        independent = [r for r in completed if r.get("independent")]
        deltas = []
        for r in completed:
            if r.get("competence_before") is not None and r.get("competence_after") is not None:
                deltas.append(float(r["competence_after"]) - float(r["competence_before"]))
        mean_delta = sum(deltas) / len(deltas) if deltas else None
        uncertainty = 1.0 if n < 5 else round(1.0 / (n ** 0.5), 3)
        reports.append(
            {
                "method_id": method_id,
                "n": n,
                "completion_rate": round(len(completed) / n, 3) if n else 0.0,
                "independent_rate": round(len(independent) / n, 3) if n else 0.0,
                "mean_competence_delta": None if mean_delta is None else round(mean_delta, 3),
                "uncertainty": uncertainty,
                "recommendation": (
                    f"{method_id} has been associated with a mean competence change of {mean_delta:.2f} "
                    f"across {len(deltas)} comparable observations."
                    if mean_delta is not None
                    else f"Not enough comparable observations to recommend {method_id}."
                ),
                "causal_claim": False,
                "uncertainty_note": "Descriptive association only; selection bias and prior knowledge are not controlled.",
            }
        )
    return reports
