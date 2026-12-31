from __future__ import annotations

import base64
import os
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FuturesTimeout
from dataclasses import dataclass
from uuid import UUID

from app.ai.context import get_ai_context
from app.ai.isolation import build_cursor_agent_options
from app.core.config import get_settings


@dataclass(frozen=True)
class LLMResult:
    content: str
    provider: str = "cursor"
    model_name: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
    duration_ms: int | None = None


def is_llm_configured() -> bool:
    """True when Cursor API key is present (preferred agent backend)."""
    return bool(os.getenv("CURSOR_API_KEY", "").strip())


def _cursor_model_id() -> str:
    # Prefer explicit Auto / Router ids from the Cursor catalog.
    return (os.getenv("CURSOR_MODEL") or "auto").strip() or "auto"


def _model_selection(model: str | None = None):
    from cursor_sdk import ModelSelection

    model_id = (model or _cursor_model_id()).strip()
    if model_id == "auto-smart":
        from cursor_sdk import ModelParameterValue

        return ModelSelection(
            id="auto-smart",
            params=[
                ModelParameterValue(
                    id="optimize_for",
                    value=(os.getenv("CURSOR_OPTIMIZE_FOR") or "balanced"),
                )
            ],
        )
    return ModelSelection(id=model_id)


def _extract_result_text(result) -> str:
    text = getattr(result, "result", None)
    if isinstance(text, str) and text.strip():
        return text.strip()
    status = getattr(result, "status", None)
    if status and status != "finished":
        raise RuntimeError(f"Cursor agent run status={status}")
    return (text or "").strip()


def _usage_from_result(result) -> tuple[int | None, int | None, int | None, int | None]:
    usage = getattr(result, "usage", None)
    duration = getattr(result, "duration_ms", None)
    if usage is None:
        return None, None, None, duration
    input_tokens = getattr(usage, "input_tokens", None)
    output_tokens = getattr(usage, "output_tokens", None)
    total_tokens = getattr(usage, "total_tokens", None)
    if total_tokens is None and input_tokens is not None and output_tokens is not None:
        total_tokens = input_tokens + output_tokens
    return (input_tokens, output_tokens, total_tokens, duration)


def _remember_provider_usage(result) -> None:
    inp, out, total, duration = _usage_from_result(result)
    ctx = get_ai_context()
    if ctx is None:
        return
    ctx.last_llm = LLMResult(
        content="",
        provider="cursor",
        model_name=_cursor_model_id(),
        input_tokens=inp,
        output_tokens=out,
        total_tokens=total,
        duration_ms=duration,
    )


def _current_user_id() -> UUID | str | None:
    ctx = get_ai_context()
    if ctx and ctx.user_id:
        return ctx.user_id
    return None


def _mark_provider_called() -> None:
    ctx = get_ai_context()
    if ctx is not None:
        ctx.provider_called = True


def _run_cursor_prompt(message, *, api_key: str, model: str | None = None):
    from cursor_sdk import Agent

    _mark_provider_called()
    settings = get_settings()
    timeout = max(1, int(settings.ai_request_timeout_seconds))
    options = build_cursor_agent_options(
        api_key=api_key,
        model_selection=_model_selection(model),
        user_id=_current_user_id(),
    )
    pool = ThreadPoolExecutor(max_workers=1)
    future = pool.submit(Agent.prompt, message, options)
    try:
        return future.result(timeout=timeout)
    except FuturesTimeout as exc:
        future.cancel()
        # Do not wait for a stuck provider call; the HTTP request must return.
        pool.shutdown(wait=False, cancel_futures=True)
        raise RuntimeError(f"Cursor agent timed out after {timeout}s") from exc
    finally:
        pool.shutdown(wait=False, cancel_futures=True)


def chat_completion(
    *,
    system: str,
    user: str,
    model: str | None = None,
    grounding: str = "hybrid",
) -> LLMResult:
    """
    One-shot academic answer via Cursor Agent (Auto by default).

    Requires CURSOR_API_KEY. Model defaults to CURSOR_MODEL or "auto".
    grounding: "strict" | "hybrid" | "general"
    """
    api_key = os.getenv("CURSOR_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("CURSOR_API_KEY not set")

    if grounding == "strict":
        ground_rule = (
            "Answer using only the sources/context in this message. "
            "If the answer is not present, say you could not find it in the provided materials."
        )
    elif grounding == "general":
        ground_rule = (
            "Answer helpfully from general academic knowledge. "
            "When course sources are present, prefer them and cite as [S#]."
        )
    else:
        ground_rule = (
            "Prefer the provided course sources and cite them as [S#] when used. "
            "If sources are missing or incomplete for a concept (definitions, background), "
            "answer using general academic knowledge and, when available, the web notes in this message. "
            "Never refuse a basic concept question just because it is not quoted in the sources — "
            "explain it clearly, then relate it to the course materials when possible."
        )

    prompt = (
        f"{system.strip()}\n\n"
        f"{user.strip()}\n\n"
        f"Instructions: {ground_rule} "
        "Do not edit files, run shell commands, or call tools. "
        "If the system message requires JSON, return JSON only with no markdown fences. "
        "Otherwise return the final answer as plain text only."
    )

    result = _run_cursor_prompt(prompt, api_key=api_key, model=model)
    _remember_provider_usage(result)
    content = _extract_result_text(result)
    if not content:
        raise RuntimeError("Cursor agent returned an empty answer")
    used_model = getattr(getattr(result, "model", None), "id", None) or (model or _cursor_model_id())
    inp, out, total, duration = _usage_from_result(result)
    llm = LLMResult(
        content=content,
        provider="cursor",
        model_name=str(used_model),
        input_tokens=inp,
        output_tokens=out,
        total_tokens=total,
        duration_ms=duration,
    )
    ctx = get_ai_context()
    if ctx is not None:
        ctx.last_llm = llm
    return llm


def recognize_handwriting(*, image_png_base64: str, mode: str = "text") -> LLMResult:
    """
    Vision-style recognition via Cursor agent with an attached PNG.
    mode: "text" | "math"
    """
    api_key = os.getenv("CURSOR_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("CURSOR_API_KEY not set")

    from cursor_sdk import SDKImage, UserMessage

    raw = image_png_base64.strip()
    if raw.startswith("data:"):
        raw = raw.split(",", 1)[-1]
    base64.b64decode(raw, validate=False)

    if mode == "math":
        instruction = (
            "This image is handwritten math. Transcribe it. "
            "Return JSON only with keys text (plain reading) and latex (LaTeX without $$ wrappers). "
            "No markdown fences."
        )
    else:
        instruction = (
            "This image is handwriting. Transcribe it to plain text. "
            "Return JSON only with keys text and latex (latex may be null). "
            "No markdown fences."
        )

    message = UserMessage(
        text=instruction,
        images=[SDKImage.data_image(raw, "image/png")],
    )
    result = _run_cursor_prompt(message, api_key=api_key)
    _remember_provider_usage(result)
    content = _extract_result_text(result)
    if not content:
        raise RuntimeError("Cursor agent returned empty handwriting recognition")
    used_model = getattr(getattr(result, "model", None), "id", None) or _cursor_model_id()
    inp, out, total, duration = _usage_from_result(result)
    return LLMResult(
        content=content,
        provider="cursor",
        model_name=str(used_model),
        input_tokens=inp,
        output_tokens=out,
        total_tokens=total,
        duration_ms=duration,
    )
