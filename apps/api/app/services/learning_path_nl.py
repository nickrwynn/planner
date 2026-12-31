from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.ai.llm import chat_completion, is_llm_configured
from app.ai.json_utils import parse_llm_json_object
from app.ai.untrusted import UNTRUSTED_SYSTEM_RULE, wrap_untrusted_source


_LEARN_RE = re.compile(
    r"(?:i want to |i'd like to |help me )?(?:learn|study|prepare for)\s+(.+?)(?:\.(?=(?-i:\s+[A-Z])|\s*$)|$)",
    re.IGNORECASE,
)
_HOURS_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*hours?\s*(?:per|a|/)\s*week",
    re.IGNORECASE,
)
_WORD_HOURS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
}
_WORD_HOURS_RE = re.compile(
    r"\b(one|two|three|four|five|six|seven|eight|nine|ten)\s+hours?\s*(?:per|a|/)\s*week",
    re.IGNORECASE,
)
_KNOW_RE = re.compile(
    r"(?:i already know|i know|familiar with)\s+(.+?)(?:\.| but |$)",
    re.IGNORECASE,
)
_LIMITED_RE = re.compile(
    r"limited\s+(.+?)\s+experience",
    re.IGNORECASE,
)


@dataclass
class PathDraft:
    title: str
    description: str
    kind: str = "general"
    objectives: list[str] = field(default_factory=list)
    prior_knowledge: str | None = None
    prerequisites: list[str] = field(default_factory=list)
    curriculum: list[str] = field(default_factory=list)
    weekly_minutes_budget: int | None = None
    assumptions: list[str] = field(default_factory=list)
    recommended_templates: list[str] = field(default_factory=list)
    estimated_effort_hours: float | None = None
    provider: str = "deterministic"


def _has_any_word(text: str, words: tuple[str, ...]) -> bool:
    return any(re.search(rf"\b{re.escape(word)}\b", text) for word in words)


def parse_path_request(message: str) -> PathDraft:
    text = (message or "").strip()
    title = "New learning path"
    match = _LEARN_RE.search(text)
    if match:
        title = match.group(1).strip(" .")
        title = re.sub(r"\s+", " ", title)
        if title:
            title = title[0].upper() + title[1:]
    hours = None
    hour_match = _HOURS_RE.search(text)
    weekly_minutes = None
    if hour_match:
        hours = float(hour_match.group(1))
        weekly_minutes = int(round(hours * 60))
    else:
        word_match = _WORD_HOURS_RE.search(text)
        if word_match:
            hours = float(_WORD_HOURS[word_match.group(1).lower()])
            weekly_minutes = int(round(hours * 60))
    prior = None
    know = _KNOW_RE.search(text)
    if know:
        prior = know.group(1).strip(" .")
    prerequisites: list[str] = []
    limited = _LIMITED_RE.search(text)
    if limited:
        prerequisites.append(limited.group(1).strip())
    kind = "general"
    lowered = title.lower()
    if _has_any_word(lowered, ("spanish", "french", "language")):
        kind = "language"
    elif _has_any_word(lowered, ("piano", "photo", "guitar", "creative")):
        kind = "creative"
    elif _has_any_word(lowered, ("ski", "skiing", "fitness", "physical")):
        kind = "physical"
    elif _has_any_word(lowered, ("certification", "exam")):
        kind = "certification"
    curriculum = [
        f"Orient to {title}",
        f"Acquire foundations for {title}",
        f"Practice applying {title}",
        f"Review and retain {title}",
    ]
    assumptions = [
        "This is a draft. Nothing is saved until you confirm.",
        "StudyFlows will not enroll you in or purchase an external course.",
    ]
    if weekly_minutes:
        assumptions.append(f"Weekly budget interpreted as {hours:g} hours.")
    return PathDraft(
        title=title[:200] or "New learning path",
        description=text,
        kind=kind,
        objectives=[f"Reach initial competence in {title}"],
        prior_knowledge=prior,
        prerequisites=prerequisites,
        curriculum=curriculum,
        weekly_minutes_budget=weekly_minutes,
        assumptions=assumptions,
        recommended_templates=["general"],
        estimated_effort_hours=hours * 8 if hours else None,
        provider="deterministic",
    )


def maybe_enrich_draft(draft: PathDraft, message: str) -> PathDraft:
    if not is_llm_configured():
        return draft
    system = (
        "Propose a Learning Path draft as JSON with keys: title, description, kind, "
        "objectives, prior_knowledge, prerequisites, curriculum, weekly_minutes_budget, "
        "assumptions, recommended_templates, estimated_effort_hours. "
        "Do not enroll or purchase courses. "
        + UNTRUSTED_SYSTEM_RULE
    )
    user = wrap_untrusted_source(source_id="NL", text=message, header="User request:")
    try:
        result = chat_completion(system=system, user=user, grounding="general")
        obj = parse_llm_json_object(result.content)
        if not isinstance(obj, dict):
            raise ValueError("Model enrichment was not a JSON object")
        title = str(obj.get("title") or draft.title).strip() or draft.title
        draft.title = title[:200]
        if obj.get("description"):
            draft.description = str(obj["description"])
        if obj.get("kind"):
            draft.kind = str(obj["kind"])[:40]
        if isinstance(obj.get("objectives"), list):
            draft.objectives = [str(x) for x in obj["objectives"] if str(x).strip()]
        if obj.get("prior_knowledge"):
            draft.prior_knowledge = str(obj["prior_knowledge"])
        if isinstance(obj.get("prerequisites"), list):
            draft.prerequisites = [str(x) for x in obj["prerequisites"] if str(x).strip()]
        if isinstance(obj.get("curriculum"), list):
            draft.curriculum = [str(x) for x in obj["curriculum"] if str(x).strip()]
        if obj.get("weekly_minutes_budget") is not None:
            try:
                draft.weekly_minutes_budget = int(obj["weekly_minutes_budget"])
            except (TypeError, ValueError):
                pass
        if obj.get("estimated_effort_hours") is not None:
            try:
                draft.estimated_effort_hours = float(obj["estimated_effort_hours"])
            except (TypeError, ValueError):
                pass
        if isinstance(obj.get("assumptions"), list):
            draft.assumptions = [str(x) for x in obj["assumptions"] if str(x).strip()]
            draft.assumptions.append("StudyFlows will not enroll you in or purchase an external course.")
        if isinstance(obj.get("recommended_templates"), list):
            draft.recommended_templates = [str(x) for x in obj["recommended_templates"] if str(x).strip()]
        draft.provider = result.provider
        return draft
    except Exception:
        draft.assumptions.append("Model enrichment failed; deterministic draft shown.")
        return draft


def draft_to_dict(draft: PathDraft) -> dict:
    return {
        "title": draft.title,
        "description": draft.description,
        "kind": draft.kind,
        "objectives": draft.objectives,
        "prior_knowledge": draft.prior_knowledge,
        "prerequisites": draft.prerequisites,
        "curriculum": draft.curriculum,
        "weekly_minutes_budget": draft.weekly_minutes_budget,
        "assumptions": draft.assumptions,
        "recommended_templates": draft.recommended_templates,
        "estimated_effort_hours": draft.estimated_effort_hours,
        "provider": draft.provider,
        "saved": False,
    }
