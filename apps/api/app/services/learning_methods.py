from __future__ import annotations

import math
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
    empty = {
        "score": 0.0,
        "coverage": 0.0,
        "correctness": 0.0,
        "relationships": 0.0,
        "misconceptions": 1.0,
        "clarity": 0.0,
        "verbatim_penalty": 0.0,
        "feedback": "Write an explanation in your own words that covers the main ideas.",
        "assisted": False,
    }
    if not student or not source:
        return empty
    coverage = len(source & student) / max(len(source), 1)
    # Correctness hypothesis: student tokens that also appear in the source.
    correctness = len(source & student) / max(len(student), 1)
    raw_correctness = correctness
    source_len = max(len((source_text or "").strip()), 1)
    student_len = len((student_text or "").strip())
    length_ratio = min(student_len / source_len, 1.0)
    verbatim_penalty = 0.0
    source_norm = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]+", " ", (source_text or "").lower())).strip()
    student_norm = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]+", " ", (student_text or "").lower())).strip()
    copied_source = bool(source_norm) and re.search(
        rf"(?:^|\s){re.escape(source_norm)}(?:\s|$)", student_norm
    ) is not None
    if coverage >= 0.85 and length_ratio > 0.6 and (correctness >= 0.65 or copied_source):
        verbatim_penalty = min(0.4, max(correctness, coverage) - 0.7)
        correctness = max(0.0, correctness - verbatim_penalty)
    relationship_markers = {"because", "therefore", "causes", "depends", "implies", "related"}
    if student & relationship_markers and coverage >= 0.2:
        relationships = min(1.0, coverage + 0.3)
    else:
        # Without relational language, keep this factor below the coaching threshold.
        relationships = min(0.3, coverage)
    misconception_markers = {"always", "never", "only"}
    unsupported_absolutes = (student & misconception_markers) - source
    misconceptions = 0.4 if unsupported_absolutes and coverage < 0.4 else 0.0
    clarity = min(1.0, student_len / 180.0)
    score = (
        RUBRIC_WEIGHTS["correctness"] * correctness
        + RUBRIC_WEIGHTS["coverage"] * coverage
        + RUBRIC_WEIGHTS["relationships"] * relationships
        + RUBRIC_WEIGHTS["misconceptions"] * (1.0 - misconceptions)
        + RUBRIC_WEIGHTS["clarity"] * clarity
    )
    if copied_source and (raw_correctness >= 0.65 or len(source) >= 4):
        # Token overlap rewards copies. Keep a detected copy below a paraphrased summary.
        # A one- or two-token source can appear inside a real explanation, so those need high token precision.
        score = min(score, 0.45)
    if verbatim_penalty >= 0.15:
        feedback = "Too close to the source. Rewrite in your own words while keeping key concepts."
    elif coverage < 0.35:
        feedback = "Low coverage of source ideas. Re-read and include more of the main points."
    elif relationships < 0.35:
        feedback = "Name how the ideas connect, for example why one concept depends on another."
    elif misconceptions > 0:
        feedback = "Check absolute claims such as always or never against the source."
    elif score >= 0.75:
        feedback = "Strong coverage with your own phrasing. Ready for review cards."
    else:
        feedback = "Decent start. Expand on missing concepts before moving on."
    return {
        "score": round(max(0.0, min(1.0, score)), 3),
        "coverage": round(coverage, 3),
        "correctness": round(correctness, 3),
        "relationships": round(relationships, 3),
        "misconceptions": round(misconceptions, 3),
        "clarity": round(clarity, 3),
        "verbatim_penalty": round(verbatim_penalty, 3),
        "feedback": feedback,
        "assisted": False,
    }


def _normalize_phrase(value: str) -> str:
    text = re.sub(r"[^a-z0-9\s]+", " ", (value or "").lower())
    words = []
    for word in text.split():
        if word.endswith("s") and len(word) > 3:
            word = word[:-1]
        words.append(word)
    return " ".join(words)


def _knows_prerequisite(known: list[str], prerequisite: str) -> bool:
    needed = _normalize_phrase(prerequisite)
    needed_tokens = set(needed.split())
    for item in known:
        have = _normalize_phrase(item)
        if not have:
            continue
        if needed == have:
            return True
        have_tokens = set(have.split())
        if needed_tokens and needed_tokens <= have_tokens:
            return True
    return False


def diagnose_prerequisites(*, topic: str, known: list[str], failed_item: str | None = None) -> dict:
    haystack = f"{topic or ''} {failed_item or ''}".lower()
    needed: list[str] = []
    if re.search(r"\blinear independence\b", haystack) and not _knows_prerequisite(known, "linear combination"):
        needed.append("linear combination")
    if re.search(r"\bphotosynthesis\b", haystack) and not _knows_prerequisite(known, "chlorophyll"):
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


def _parse_numeric_value(value: str) -> float:
    text = (value or "").strip()
    try:
        return float(text)
    except ValueError:
        pass
    if text.count("/") != 1:
        raise ValueError("non_numeric")
    numerator_text, denominator_text = text.split("/")
    numerator = float(numerator_text.strip())
    denominator = float(denominator_text.strip())
    if denominator == 0 or not math.isfinite(numerator) or not math.isfinite(denominator):
        raise ValueError("non_numeric")
    return numerator / denominator


def validate_numeric_equivalence(left: str, right: str, *, tolerance: float = 1e-9) -> dict:
    try:
        lv = _parse_numeric_value(left)
        rv = _parse_numeric_value(right)
    except ValueError:
        return {"ok": False, "reason": "non_numeric", "scope": "numeric equality only"}
    if math.isnan(lv) or math.isnan(rv):
        matched = False
    elif math.isinf(lv) or math.isinf(rv):
        matched = lv == rv
    else:
        matched = abs(lv - rv) <= tolerance
    return {
        "ok": matched,
        "reason": "within_tolerance" if matched else "mismatch",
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
