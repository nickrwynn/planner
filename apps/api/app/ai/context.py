from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Iterator
from uuid import UUID

from sqlalchemy.orm import Session


@dataclass
class AIRequestContext:
    user_id: UUID | None = None
    db: Session | None = None
    endpoint: str | None = None
    capability: str = "tutoring"
    untrusted_upload: bool = False
    last_llm: object | None = None
    provider_called: bool = False


_CTX: ContextVar[AIRequestContext | None] = ContextVar("studyflows_ai_request", default=None)


def get_ai_context() -> AIRequestContext | None:
    return _CTX.get()


@contextmanager
def ai_request_context(
    *,
    user_id: UUID | None,
    db: Session | None,
    endpoint: str,
    capability: str = "tutoring",
    untrusted_upload: bool = False,
) -> Iterator[AIRequestContext]:
    ctx = AIRequestContext(
        user_id=user_id,
        db=db,
        endpoint=endpoint,
        capability=capability,
        untrusted_upload=untrusted_upload,
    )
    token = _CTX.set(ctx)
    try:
        yield ctx
    finally:
        _CTX.reset(token)
