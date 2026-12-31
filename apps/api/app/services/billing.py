from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.models.billing_transaction import BillingTransaction
from app.models.course import Course
from app.models.entitlement import Entitlement
from app.models.note_document import NoteDocument
from app.models.resource import Resource
from app.models.subscription import Subscription
from app.models.task import Task
from app.models.usage_ledger import UsageLedger
from app.models.user import User
from app.services.storekit import (
    transaction_expires_at,
    transaction_original_id,
    transaction_product_id,
    verify_signed_transaction,
)

PLAN_RANK = {"free": 0, "calendar": 1, "complete": 2}

PLAN_FEATURES: dict[str, dict[str, bool]] = {
    "free": {
        "learning_paths": True,
        "manual_calendar": True,
        "notes": True,
        "basic_studyflows": True,
        "canvas": True,
        "limited_ai": True,
        "expanded_ai_scheduling": False,
        "advanced_analytics": False,
        "adaptive_recommendations": False,
        "advanced_tutoring": False,
        "expanded_storage": False,
    },
    "calendar": {
        "learning_paths": True,
        "manual_calendar": True,
        "notes": True,
        "basic_studyflows": True,
        "canvas": True,
        "limited_ai": True,
        "expanded_ai_scheduling": True,
        "advanced_analytics": False,
        "adaptive_recommendations": False,
        "advanced_tutoring": False,
        "expanded_storage": False,
    },
    "complete": {
        "learning_paths": True,
        "manual_calendar": True,
        "notes": True,
        "basic_studyflows": True,
        "canvas": True,
        "limited_ai": False,
        "expanded_ai_scheduling": True,
        "advanced_analytics": True,
        "adaptive_recommendations": True,
        "advanced_tutoring": True,
        "expanded_storage": True,
    },
}


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _aware(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def catalog_products(settings: Settings | None = None) -> list[dict]:
    settings = settings or get_settings()
    return [
        {
            "product_id": settings.apple_iap_calendar_monthly_id,
            "plan": "calendar",
            "interval": "month",
            "price_cents": 499,
            "currency": "USD",
            "display_price": "$4.99",
        },
        {
            "product_id": settings.apple_iap_calendar_yearly_id,
            "plan": "calendar",
            "interval": "year",
            "price_cents": 3999,
            "currency": "USD",
            "display_price": "$39.99",
        },
        {
            "product_id": settings.apple_iap_complete_monthly_id,
            "plan": "complete",
            "interval": "month",
            "price_cents": 899,
            "currency": "USD",
            "display_price": "$8.99",
        },
        {
            "product_id": settings.apple_iap_complete_yearly_id,
            "plan": "complete",
            "interval": "year",
            "price_cents": 7999,
            "currency": "USD",
            "display_price": "$79.99",
        },
    ]


def product_by_id(product_id: str, settings: Settings | None = None) -> dict:
    for item in catalog_products(settings):
        if item["product_id"] == product_id:
            return item
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unknown product")


def catalog_payload(settings: Settings | None = None) -> dict:
    settings = settings or get_settings()
    return {
        "currency": "USD",
        "trial_days": settings.billing_trial_days,
        "trial_plan": "complete",
        "products": catalog_products(settings),
        "plans": [
            {"id": "free", "name": "Free", "monthly_cents": 0, "yearly_cents": 0},
            {"id": "calendar", "name": "StudyFlows Calendar", "monthly_cents": 499, "yearly_cents": 3999},
            {"id": "complete", "name": "StudyFlows Complete", "monthly_cents": 899, "yearly_cents": 7999},
        ],
    }


def ai_cap_for_plan(plan: str, settings: Settings | None = None) -> int:
    settings = settings or get_settings()
    if plan == "complete":
        return int(settings.billing_complete_ai_requests_per_day)
    if plan == "calendar":
        return int(settings.billing_calendar_ai_requests_per_day)
    return int(settings.billing_free_ai_requests_per_day)


def _subscription_for(db: Session, user_id: UUID) -> Subscription | None:
    return db.execute(select(Subscription).where(Subscription.user_id == user_id)).scalars().first()


def _entitlement_for(db: Session, user_id: UUID) -> Entitlement | None:
    return db.execute(select(Entitlement).where(Entitlement.user_id == user_id)).scalars().first()


def start_trial_if_needed(db: Session, user: User, settings: Settings | None = None) -> Subscription:
    settings = settings or get_settings()
    existing = _subscription_for(db, user.id)
    if existing is not None:
        return existing
    now = utcnow()
    sub = Subscription(
        user_id=user.id,
        plan="complete",
        interval="none",
        status="trialing",
        source="trial",
        trial_started_at=now,
        trial_ends_at=now + timedelta(days=int(settings.billing_trial_days)),
        current_period_end=now + timedelta(days=int(settings.billing_trial_days)),
        cancel_at_period_end=False,
    )
    db.add(sub)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = _subscription_for(db, user.id)
        if existing is not None:
            return existing
        raise
    db.refresh(sub)
    return sub


def _paid_active(sub: Subscription, now: datetime) -> bool:
    if sub.source not in {"storekit", "test"}:
        return False
    if sub.status not in {"active", "canceled"}:
        return False
    end = _aware(sub.current_period_end)
    if end is None:
        return sub.status == "active"
    return end >= now


def effective_plan(sub: Subscription, now: datetime | None = None) -> tuple[str, str, str]:
    now = now or utcnow()
    trial_end = _aware(sub.trial_ends_at)
    if sub.status == "trialing" and trial_end and trial_end >= now:
        return "complete", "trial", "trialing"
    if _paid_active(sub, now):
        return sub.plan if sub.plan in PLAN_FEATURES else "free", sub.source, "active"
    return "free", "free", "free"


def refresh_entitlement(db: Session, user: User, settings: Settings | None = None) -> Entitlement:
    settings = settings or get_settings()
    sub = start_trial_if_needed(db, user, settings)
    plan, source, _status = effective_plan(sub)
    expires = None
    if source == "trial":
        expires = _aware(sub.trial_ends_at)
    elif source in {"storekit", "test"}:
        expires = _aware(sub.current_period_end)
    row = _entitlement_for(db, user.id)
    features = dict(PLAN_FEATURES[plan])
    if row is None:
        row = Entitlement(
            user_id=user.id,
            plan=plan,
            source=source,
            features_json=features,
            expires_at=expires,
        )
        db.add(row)
    else:
        row.plan = plan
        row.source = source
        row.features_json = features
        row.expires_at = expires
        db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        row = _entitlement_for(db, user.id)
        if row is None:
            raise
        row.plan = plan
        row.source = source
        row.features_json = features
        row.expires_at = expires
        db.add(row)
        db.commit()
    db.refresh(row)
    return row


def usage_today(db: Session, user_id: UUID) -> int:
    start = utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    total = db.execute(
        select(func.coalesce(func.sum(UsageLedger.units), 0)).where(
            UsageLedger.user_id == user_id,
            UsageLedger.kind == "ai_request",
            UsageLedger.created_at >= start,
        )
    ).scalar_one()
    return int(total or 0)


def entitlement_payload(db: Session, user: User, settings: Settings | None = None) -> dict:
    settings = settings or get_settings()
    sub = start_trial_if_needed(db, user, settings)
    row = refresh_entitlement(db, user, settings)
    plan, source, status_value = effective_plan(sub)
    cap = ai_cap_for_plan(plan, settings)
    used = usage_today(db, user.id)
    remaining = max(0, cap - used)
    return {
        "plan": plan,
        "source": source,
        "status": status_value,
        "interval": sub.interval,
        "trial_ends_at": _aware(sub.trial_ends_at).isoformat() if sub.trial_ends_at else None,
        "current_period_end": _aware(sub.current_period_end).isoformat() if sub.current_period_end else None,
        "expires_at": _aware(row.expires_at).isoformat() if row.expires_at else None,
        "features": row.features_json,
        "ai_requests_per_day": cap,
        "ai_requests_used_today": used,
        "ai_requests_remaining_today": remaining,
        "export_available": True,
    }


def require_ai_budget(db: Session, user: User, endpoint: str) -> None:
    settings = get_settings()
    refresh_entitlement(db, user, settings)
    locked = db.execute(
        select(Entitlement).where(Entitlement.user_id == user.id).with_for_update()
    ).scalars().first()
    plan = locked.plan if locked is not None else "free"
    cap = ai_cap_for_plan(plan, settings)
    used = usage_today(db, user.id)
    if used >= cap:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="AI usage limit reached for the current plan",
        )
    db.add(
        UsageLedger(
            user_id=user.id,
            kind="ai_request",
            units=1,
            endpoint=endpoint,
            plan=plan,
            metadata_json={"reserved": True},
        )
    )
    db.commit()


def refund_ai_reservation(db: Session, user: User, endpoint: str) -> None:
    start = utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    row = (
        db.execute(
            select(UsageLedger)
            .where(
                UsageLedger.user_id == user.id,
                UsageLedger.kind == "ai_request",
                UsageLedger.endpoint == endpoint,
                UsageLedger.created_at >= start,
            )
            .order_by(UsageLedger.created_at.desc())
        )
        .scalars()
        .first()
    )
    if row is None:
        return
    db.delete(row)
    db.commit()


def record_ai_usage_ledger(
    db: Session,
    *,
    user: User,
    endpoint: str,
    metadata_json: dict | None = None,
) -> None:
    # Budget is reserved in require_ai_budget so concurrent calls cannot overrun the cap.
    _ = (db, user, endpoint, metadata_json)


def _period_end_for_interval(interval: str, now: datetime) -> datetime:
    if interval == "year":
        return now + timedelta(days=365)
    return now + timedelta(days=31)


def apply_product_grant(
    db: Session,
    user: User,
    *,
    product_id: str,
    source: str,
    original_transaction_id: str | None,
    expires_at: datetime | None,
    settings: Settings | None = None,
) -> dict:
    settings = settings or get_settings()
    product = product_by_id(product_id, settings)
    start_trial_if_needed(db, user, settings)
    sub = _subscription_for(db, user.id)
    assert sub is not None
    now = utcnow()
    sub.plan = product["plan"]
    sub.interval = product["interval"]
    sub.status = "active"
    sub.source = source
    sub.product_id = product_id
    sub.original_transaction_id = original_transaction_id
    sub.current_period_end = expires_at or _period_end_for_interval(product["interval"], now)
    sub.cancel_at_period_end = False
    db.add(sub)
    db.commit()
    return entitlement_payload(db, user, settings)


def apply_signed_transaction(db: Session, user: User, token: str, settings: Settings | None = None) -> dict:
    settings = settings or get_settings()
    payload = verify_signed_transaction(token, settings)
    product_id = transaction_product_id(payload)
    if not product_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Transaction missing product")
    if payload.get("revocationDate") or payload.get("revocation_date") or payload.get("refunded"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Transaction has been refunded or revoked")
    original_id = transaction_original_id(payload) or None
    if original_id:
        claimed = db.execute(
            select(BillingTransaction).where(BillingTransaction.original_transaction_id == original_id)
        ).scalars().first()
        if claimed is not None and claimed.user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Transaction already belongs to another account",
            )
        if claimed is not None and claimed.status in {"refunded", "revoked", "expired"}:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Transaction is no longer active")
    expires_at = transaction_expires_at(payload)
    if expires_at is not None and expires_at < utcnow():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Transaction has expired")
    source = "test" if token.startswith("sftest.") else "storekit"
    granted = apply_product_grant(
        db,
        user,
        product_id=product_id,
        source=source,
        original_transaction_id=original_id,
        expires_at=expires_at,
        settings=settings,
    )
    if original_id:
        _claim_transaction(db, user, original_id, product_id, granted["plan"])
    return granted


def _claim_transaction(db: Session, user: User, original_id: str, product_id: str, plan: str) -> None:
    existing = db.execute(
        select(BillingTransaction).where(BillingTransaction.original_transaction_id == original_id)
    ).scalars().first()
    if existing is not None:
        if existing.user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Transaction already belongs to another account",
            )
        if existing.status in {"refunded", "revoked", "expired"}:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Transaction is no longer active")
        existing.product_id = product_id
        existing.plan = plan
        existing.status = "active"
        db.add(existing)
        db.commit()
        return
    db.add(
        BillingTransaction(
            user_id=user.id,
            original_transaction_id=original_id,
            product_id=product_id,
            plan=plan,
            status="active",
        )
    )
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        taken = db.execute(
            select(BillingTransaction).where(BillingTransaction.original_transaction_id == original_id)
        ).scalars().first()
        if taken is not None and taken.user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Transaction already belongs to another account",
            )


def restore_signed_transactions(db: Session, user: User, tokens: list[str], settings: Settings | None = None) -> dict:
    settings = settings or get_settings()
    best: tuple[int, datetime | None, str] | None = None
    for token in tokens:
        payload = verify_signed_transaction(token, settings)
        if payload.get("revocationDate") or payload.get("revocation_date") or payload.get("refunded"):
            continue
        expires = transaction_expires_at(payload)
        if expires is not None and expires < utcnow():
            continue
        product_id = transaction_product_id(payload)
        if not product_id:
            continue
        original_id = transaction_original_id(payload) or None
        if original_id:
            claimed = db.execute(
                select(BillingTransaction).where(BillingTransaction.original_transaction_id == original_id)
            ).scalars().first()
            if claimed is not None and claimed.status in {"refunded", "revoked", "expired"}:
                continue
        product = product_by_id(product_id, settings)
        rank = PLAN_RANK.get(product["plan"], 0)
        candidate = (rank, expires, token)
        if best is None or candidate[0] > best[0] or (
            candidate[0] == best[0] and (candidate[1] or utcnow()) >= (best[1] or utcnow())
        ):
            best = candidate
    if best is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No active transactions to restore")
    return apply_signed_transaction(db, user, best[2], settings)


def _unwrap_notification_payload(payload: dict, settings: Settings | None = None) -> dict:
    settings = settings or get_settings()
    data = payload.get("data") if isinstance(payload.get("data"), dict) else {}
    signed = data.get("signedTransactionInfo") or payload.get("signedTransactionInfo")
    if not signed:
        return payload
    nested = verify_signed_transaction(str(signed), settings)
    merged = dict(payload)
    merged.update(nested)
    return merged


def apply_storekit_notification(db: Session, payload: dict, settings: Settings | None = None) -> dict:
    settings = settings or get_settings()
    payload = _unwrap_notification_payload(payload, settings)
    notification = str(payload.get("notificationType") or payload.get("notification_type") or "").upper()
    original_id = transaction_original_id(payload) or str(payload.get("originalTransactionId") or "")
    if not original_id:
        return {"ok": True, "notification": notification, "updated": False}
    claimed = db.execute(
        select(BillingTransaction).where(BillingTransaction.original_transaction_id == original_id)
    ).scalars().first()
    if claimed is None:
        return {"ok": True, "notification": notification, "updated": False}
    user = db.get(User, claimed.user_id)
    sub = _subscription_for(db, claimed.user_id)
    if user is None or sub is None:
        return {"ok": True, "notification": notification, "updated": False}
    current_id = sub.original_transaction_id
    is_current = not current_id or current_id == original_id
    if notification in {"REFUND", "REVOKE", "EXPIRED", "GRACE_PERIOD_EXPIRED"}:
        claimed.status = "refunded" if notification in {"REFUND", "REVOKE"} else "expired"
        db.add(claimed)
        db.commit()
        if is_current:
            sub.status = "expired"
            sub.plan = "free"
            sub.source = "free"
            db.add(sub)
            db.commit()
            refresh_entitlement(db, user)
            return {"ok": True, "notification": notification, "updated": True}
        return {"ok": True, "notification": notification, "updated": False}
    if notification == "DID_CHANGE_RENEWAL_STATUS":
        if not is_current:
            return {"ok": True, "notification": notification, "updated": False}
        subtype = str(payload.get("subtype") or "").upper()
        auto_renew = payload.get("autoRenewStatus")
        disabled = subtype == "AUTO_RENEW_DISABLED" or auto_renew in {0, "0", False}
        sub.cancel_at_period_end = bool(disabled)
        if not disabled:
            sub.cancel_at_period_end = False
        db.add(sub)
        db.commit()
        return {"ok": True, "notification": notification, "updated": True}
    if notification in {"DID_RENEW", "SUBSCRIBED"}:
        if not is_current and PLAN_RANK.get(claimed.plan, 0) < PLAN_RANK.get(sub.plan, 0):
            return {"ok": True, "notification": notification, "updated": False}
        product_id = transaction_product_id(payload) or claimed.product_id
        apply_product_grant(
            db,
            user,
            product_id=product_id,
            source="storekit",
            original_transaction_id=original_id,
            expires_at=transaction_expires_at(payload),
        )
        claimed.status = "active"
        db.add(claimed)
        db.commit()
        return {"ok": True, "notification": notification, "updated": True}
    return {"ok": True, "notification": notification, "updated": False}


def export_user_data(db: Session, user: User) -> dict:
    courses = db.execute(select(Course).where(Course.user_id == user.id)).scalars().all()
    tasks = db.execute(select(Task).where(Task.user_id == user.id)).scalars().all()
    resources = db.execute(select(Resource).where(Resource.user_id == user.id)).scalars().all()
    notes = db.execute(select(NoteDocument).where(NoteDocument.user_id == user.id)).scalars().all()
    entitlement = entitlement_payload(db, user)
    return {
        "user": {"id": str(user.id), "email": user.email, "name": user.name},
        "entitlement": {"plan": entitlement["plan"], "status": entitlement["status"]},
        "courses": [{"id": str(c.id), "name": c.name} for c in courses],
        "tasks": [{"id": str(t.id), "title": t.title, "status": t.status} for t in tasks],
        "resources": [{"id": str(r.id), "title": r.title} for r in resources],
        "notes": [{"id": str(n.id), "title": getattr(n, "title", None)} for n in notes],
        "exported_at": utcnow().isoformat(),
    }
