from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.ai_usage_log import AIUsageLog


class AIBudgetExceeded(Exception):
    def __init__(self, detail: str):
        super().__init__(detail)
        self.detail = detail


class AIBudgetUnavailable(Exception):
    def __init__(self, detail: str = "AI usage ledger unavailable"):
        super().__init__(detail)
        self.detail = detail


@dataclass(frozen=True)
class BudgetSnapshot:
    plan: str
    daily_requests: int
    monthly_requests: int
    daily_tokens: int
    daily_request_cap: int
    monthly_request_cap: int
    daily_token_cap: int


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _count_requests(db: Session, *, user_id: UUID, since: datetime) -> int:
    q = select(func.count()).select_from(AIUsageLog).where(
        AIUsageLog.user_id == user_id,
        AIUsageLog.created_at >= since,
        AIUsageLog.status.in_(("ok", "error", "reserved")),
    )
    return int(db.execute(q).scalar_one() or 0)


def _sum_tokens(db: Session, *, user_id: UUID, since: datetime) -> int:
    q = select(func.coalesce(func.sum(AIUsageLog.total_tokens), 0)).where(
        AIUsageLog.user_id == user_id,
        AIUsageLog.created_at >= since,
        AIUsageLog.status.in_(("ok", "error", "reserved")),
    )
    return int(db.execute(q).scalar_one() or 0)


def snapshot_budget(db: Session, *, user_id: UUID, plan: str = "free") -> BudgetSnapshot:
    settings = get_settings()
    now = _utcnow()
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    month_start = day_start.replace(day=1)
    try:
        daily_requests = _count_requests(db, user_id=user_id, since=day_start)
        monthly_requests = _count_requests(db, user_id=user_id, since=month_start)
        daily_tokens = _sum_tokens(db, user_id=user_id, since=day_start)
    except Exception as exc:  # fail closed
        raise AIBudgetUnavailable(f"AI usage ledger unavailable: {exc}") from exc
    return BudgetSnapshot(
        plan=plan,
        daily_requests=daily_requests,
        monthly_requests=monthly_requests,
        daily_tokens=daily_tokens,
        daily_request_cap=settings.ai_free_tier_daily_request_cap,
        monthly_request_cap=settings.ai_free_tier_monthly_request_cap,
        daily_token_cap=settings.ai_free_tier_daily_token_cap,
    )


def enforce_ai_budget(db: Session, *, user_id: UUID, plan: str = "free") -> BudgetSnapshot:
    """Reject the call when a configured free-tier cap is already reached.

    Cap value 0 means no requests/tokens allowed. Placeholder numbers are not
    owner-approved; see OWNER_DECISIONS.md.
    """
    snap = snapshot_budget(db, user_id=user_id, plan=plan)
    if snap.daily_request_cap >= 0 and snap.daily_requests >= snap.daily_request_cap:
        raise AIBudgetExceeded("Daily AI request cap reached")
    if snap.monthly_request_cap >= 0 and snap.monthly_requests >= snap.monthly_request_cap:
        raise AIBudgetExceeded("Monthly AI request cap reached")
    if snap.daily_token_cap >= 0 and snap.daily_tokens >= snap.daily_token_cap:
        raise AIBudgetExceeded("Daily AI token cap reached")
    return snap


def reserve_ai_usage(
    db: Session,
    *,
    user_id: UUID,
    endpoint: str,
    capability: str,
    plan: str = "free",
) -> AIUsageLog:
    enforce_ai_budget(db, user_id=user_id, plan=plan)
    row = AIUsageLog(
        user_id=user_id,
        endpoint=endpoint,
        status="reserved",
        capability=capability,
        budget_plan=plan,
        metadata_json={"reserved": True},
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def finalize_ai_usage(
    db: Session,
    row: AIUsageLog | None,
    *,
    status: str,
    provider: str | None = None,
    model_name: str | None = None,
    input_tokens: int | None = None,
    output_tokens: int | None = None,
    total_tokens: int | None = None,
    cost_usd: float | None = None,
    latency_ms: float | None = None,
    metadata_json: dict | None = None,
) -> None:
    if row is None:
        return
    row.status = status
    if provider is not None:
        row.provider = provider
    if model_name is not None:
        row.model_name = model_name
    row.input_tokens = input_tokens
    row.output_tokens = output_tokens
    row.total_tokens = total_tokens
    row.cost_usd = cost_usd
    row.latency_ms = latency_ms
    if metadata_json is not None:
        row.metadata_json = metadata_json
    db.add(row)
    db.commit()


def estimate_cost_usd(*, total_tokens: int | None) -> float | None:
    if total_tokens is None:
        return None
    settings = get_settings()
    rate = settings.ai_estimated_usd_per_1k_tokens
    return round((total_tokens / 1000.0) * rate, 6)


# Imported by tests that freeze time windows.
DAY = timedelta(days=1)
