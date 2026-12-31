from __future__ import annotations

import re
from dataclasses import dataclass


RUBRIC_WEIGHTS = {
    "correctness": 0.35,
    "coverage": 0.25,
    "relationships": 0.20,
    "misconceptions": 0.15,
    "clarity": 0.05,
}

KNOWLEDGE_TYPES = [
    "declarative",
    "conceptual",
    "procedural",
    "perceptual",
    "motor",
]

ASSISTANCE_LEVELS = [
    "demonstration",
    "guided",
    "partial",
    "hinted_independent",
    "independent",
    "transfer",
]

REPRESENTATIONS = [
    "intuitive",
    "formal",
    "notation",
    "visual",
    "concrete",
    "analogy",
    "interactive",
    "audio",
    "procedural",
    "expert",
    "real_world",
]


def _tokens(text: str) -> set[str]:
    return {m.group(0) for m in re.finditer(r"[a-z0-9']+", (text or "").lower()) if len(m.group(0)) > 2}


def score_summary_rubric(*, source_text: str, student_text: str) -> dict:
    source = _tokens(source_text)
    student = _tokens(student_text)
    if not student:
        return {
            "score": 0.0,
            "coverage": 0.0,
            "correctness": 0.0,
            "relationships": 0.0,
            "misconceptions": 1.0,
            "clarity": 0.0,
            "feedback": "Write an explanation in your own words that covers the main ideas.",
            "assisted": False,
        }
    coverage = len(source & student) / max(len(source), 1)
    # Correctness hypothesis: student tokens that also appear in the source.
    correctness = len(source & student) / max(len(student), 1)
    relationship_markers = {"because", "therefore", "causes", "depends", "implies", "related"}
    relationships = 1.0 if student & relationship_markers else min(1.0, coverage)
    misconception_markers = {"always", "never", "only"}
    misconceptions = 0.4 if student & misconception_markers and coverage < 0.4 else 0.0
    clarity = min(1.0, len(student_text.strip()) / 180.0)
    score = (
        RUBRIC_WEIGHTS["correctness"] * correctness
        + RUBRIC_WEIGHTS["coverage"] * coverage
        + RUBRIC_WEIGHTS["relationships"] * relationships
        + RUBRIC_WEIGHTS["misconceptions"] * (1.0 - misconceptions)
        + RUBRIC_WEIGHTS["clarity"] * clarity
    )
    return {
        "score": round(score, 3),
        "coverage": round(coverage, 3),
        "correctness": round(correctness, 3),
        "relationships": round(relationships, 3),
        "misconceptions": round(misconceptions, 3),
        "clarity": round(clarity, 3),
        "feedback": "Rubric score uses correctness, coverage, relationships, misconceptions, and clarity.",
        "assisted": False,
    }


def diagnose_prerequisites(*, topic: str, known: list[str], failed_item: str | None = None) -> dict:
    topic_l = (topic or "").lower()
    known_l = {k.lower() for k in known}
    needed: list[str] = []
    if "linear independence" in topic_l or "linear independence" in (failed_item or "").lower():
        if "linear combination" not in known_l:
            needed.append("linear combination")
    if "photosynthesis" in topic_l and "chlorophyll" not in known_l:
        needed.append("chlorophyll")
    return {
        "topic": topic,
        "missing_prerequisites": needed,
        "ready": not needed,
        "overtest": False,
    }


def next_representation(current: str | None) -> str:
    if current not in REPRESENTATIONS:
        return REPRESENTATIONS[0]
    idx = REPRESENTATIONS.index(current)
    return REPRESENTATIONS[(idx + 1) % len(REPRESENTATIONS)]


def assistance_counts_as_independent(level: str | None) -> bool:
    return level in {"independent", "transfer"}


def validate_numeric_equivalence(left: str, right: str, *, tolerance: float = 1e-9) -> dict:
    try:
        lv = float(left)
        rv = float(right)
    except ValueError:
        return {"ok": False, "reason": "non_numeric", "scope": "numeric equality only"}
    return {
        "ok": abs(lv - rv) <= tolerance,
        "reason": "within_tolerance" if abs(lv - rv) <= tolerance else "mismatch",
        "scope": "numeric equality only; not a proof of symbolic identity",
    }


@dataclass
class TicSample:
    active_ms: int
    independent_success: bool


def compute_tic_ms(samples: list[TicSample]) -> int | None:
    elapsed = 0
    for sample in samples:
        elapsed += max(0, sample.active_ms)
        if sample.independent_success:
            return elapsed
    return None
