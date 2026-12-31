from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CapabilityRoute:
    capability: str
    engine: str
    notes: str


# Least complex reliable engine first. Cursor remains an adapter for tutoring.
CAPABILITY_ROUTES: dict[str, CapabilityRoute] = {
    "complete": CapabilityRoute("complete", "cursor_adapter", "Short note continuation; on-device is preferred on clients."),
    "tutoring": CapabilityRoute("tutoring", "cursor_adapter", "Ask / explanations."),
    "study_artifact": CapabilityRoute("study_artifact", "cursor_adapter", "Summaries, flashcards, quizzes, sample problems."),
    "handwriting": CapabilityRoute("handwriting", "cursor_adapter", "Cloud handwriting fallback."),
    "math_validate": CapabilityRoute("math_validate", "deterministic", "SymPy or numeric checks when WP-P1-LRN-01 lands."),
    "schedule_solve": CapabilityRoute("schedule_solve", "deterministic", "Calendar solver must work with providers disabled."),
    "embeddings": CapabilityRoute("embeddings", "configured_embeddings", "Optional OpenAI or local embeddings."),
    "local_inference": CapabilityRoute("local_inference", "disabled", "SFAI-003: not promoted; benchmark harness only."),
}


def route_capability(capability: str) -> CapabilityRoute:
    return CAPABILITY_ROUTES.get(
        capability,
        CapabilityRoute(capability, "cursor_adapter", "Default adapter route."),
    )


def provider_inventory() -> list[dict]:
    return [
        {
            "id": "cursor",
            "role": "adapter",
            "enabled_when": "CURSOR_API_KEY set and isolation policy applied",
        },
        {
            "id": "deterministic",
            "role": "baseline",
            "enabled_when": "always",
        },
        {
            "id": "local_stub",
            "role": "benchmark_only",
            "enabled_when": "eval harness; never production tutoring",
        },
        {
            "id": "openai_embeddings",
            "role": "optional_embeddings",
            "enabled_when": "EMBEDDINGS_PROVIDER=openai and OPENAI_API_KEY set",
        },
    ]
