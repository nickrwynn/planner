from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import get_settings
from app.main import create_app
from app.models.subscription import Subscription
from app.models.usage_ledger import UsageLedger
from app.models.user import User
from app.services.storekit import sign_test_transaction


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def test_catalog_uses_approved_prices(client):
    res = client.get("/billing/catalog")
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["trial_days"] == 14
    assert body["trial_plan"] == "complete"
    prices = {(p["plan"], p["interval"]): p["price_cents"] for p in body["products"]}
    assert prices[("calendar", "month")] == 499
    assert prices[("calendar", "year")] == 3999
    assert prices[("complete", "month")] == 899
    assert prices[("complete", "year")] == 7999
    displays = {(p["plan"], p["interval"]): p["display_price"] for p in body["products"]}
    assert displays[("calendar", "month")] == "$4.99"
    assert displays[("complete", "year")] == "$79.99"


def test_first_entitlement_starts_fourteen_day_complete_trial(client):
    res = client.get("/billing/entitlements")
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["plan"] == "complete"
    assert body["status"] == "trialing"
    assert body["source"] == "trial"
    assert body["features"]["advanced_tutoring"] is True
    ends = datetime.fromisoformat(body["trial_ends_at"])
    delta = ends - _utcnow()
    assert timedelta(days=13) < delta < timedelta(days=15)

    again = client.post("/billing/trial/start")
    assert again.status_code == 200
    assert again.json()["trial_ends_at"] == body["trial_ends_at"]


def test_expired_trial_falls_back_to_free_and_keeps_export(client, db_session):
    first = client.get("/billing/entitlements")
    assert first.status_code == 200
    user = db_session.execute(select(User).order_by(User.created_at.asc())).scalars().first()
    assert user is not None
    sub = db_session.execute(select(Subscription).where(Subscription.user_id == user.id)).scalars().first()
    assert sub is not None
    sub.trial_ends_at = _utcnow() - timedelta(minutes=1)
    sub.current_period_end = sub.trial_ends_at
    db_session.add(sub)
    db_session.commit()

    course = client.post("/courses", json={"name": "Keep After Downgrade"})
    assert course.status_code == 200, course.text

    after = client.get("/billing/entitlements")
    assert after.status_code == 200
    body = after.json()
    assert body["plan"] == "free"
    assert body["status"] == "free"
    assert body["features"]["advanced_tutoring"] is False
    assert body["export_available"] is True

    exported = client.get("/billing/export")
    assert exported.status_code == 200, exported.text
    payload = exported.json()
    names = [c["name"] for c in payload["courses"]]
    assert "Keep After Downgrade" in names
    courses = client.get("/courses")
    assert courses.status_code == 200
    assert any(c["name"] == "Keep After Downgrade" for c in courses.json())


def test_client_cannot_write_plan(client):
    before = client.get("/billing/entitlements").json()
    denied = client.patch("/billing/entitlements", json={"plan": "complete"})
    assert denied.status_code == 403
    after = client.get("/billing/entitlements").json()
    assert after["plan"] == before["plan"]
    assert after["source"] == before["source"]


def test_storekit_test_transaction_grants_calendar(client):
    settings = get_settings()
    token = sign_test_transaction(
        {
            "product_id": settings.apple_iap_calendar_monthly_id,
            "transaction_id": "txn-calendar-1",
            "original_transaction_id": "orig-calendar-1",
            "bundle_id": settings.apple_iap_bundle_id,
        },
        settings.billing_test_hmac_secret,
    )
    res = client.post("/billing/storekit/transactions", json={"signed_transaction": token})
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["plan"] == "calendar"
    assert body["source"] == "test"
    assert body["features"]["expanded_ai_scheduling"] is True
    assert body["features"]["advanced_tutoring"] is False


def test_forged_transaction_is_rejected(client):
    res = client.post(
        "/billing/storekit/transactions",
        json={"signed_transaction": "sftest.aaaa.bbbb"},
    )
    assert res.status_code == 400
    appleish = client.post(
        "/billing/storekit/transactions",
        json={"signed_transaction": "aaa.bbb.ccc"},
    )
    assert appleish.status_code == 400


def test_transaction_cannot_be_claimed_by_another_user(client, db_session):
    settings = get_settings()
    token = sign_test_transaction(
        {
            "product_id": settings.apple_iap_complete_yearly_id,
            "transaction_id": "txn-shared",
            "original_transaction_id": "orig-shared",
        },
        settings.billing_test_hmac_secret,
    )
    first = client.post("/billing/storekit/transactions", json={"signed_transaction": token})
    assert first.status_code == 200, first.text

    other = User(email="other-billing@example.com", name="Other")
    db_session.add(other)
    db_session.commit()
    db_session.refresh(other)

    stolen = client.post(
        "/billing/storekit/transactions",
        json={"signed_transaction": token},
        headers={"X-User-Id": str(other.id)},
    )
    assert stolen.status_code == 409


def test_test_purchase_endpoint_grants_complete(client):
    settings = get_settings()
    res = client.post(
        "/billing/test/purchase",
        json={"product_id": settings.apple_iap_complete_monthly_id},
    )
    assert res.status_code == 200, res.text
    assert res.json()["plan"] == "complete"
    assert res.json()["source"] == "test"


def test_ai_budget_bypass_rejected_on_free_tier(client, db_session, monkeypatch):
    monkeypatch.setenv("BILLING_FREE_AI_REQUESTS_PER_DAY", "1")
    get_settings.cache_clear()

    client.get("/billing/entitlements")
    user = db_session.execute(select(User).order_by(User.created_at.asc())).scalars().first()
    sub = db_session.execute(select(Subscription).where(Subscription.user_id == user.id)).scalars().first()
    sub.trial_ends_at = _utcnow() - timedelta(days=1)
    sub.status = "trialing"
    db_session.add(sub)
    db_session.add(
        UsageLedger(user_id=user.id, kind="ai_request", units=1, endpoint="/ai/complete", plan="free")
    )
    db_session.commit()

    blocked = client.post("/ai/complete", json={"text": "hello world"})
    assert blocked.status_code == 402, blocked.text
    usage = client.get("/billing/usage")
    assert usage.status_code == 200
    assert usage.json()["ai_requests_remaining_today"] == 0


def test_ai_usage_ledger_records_successful_complete(client, db_session, monkeypatch):
    monkeypatch.setenv("BILLING_COMPLETE_AI_REQUESTS_PER_DAY", "200")
    get_settings.cache_clear()
    before = client.get("/billing/usage").json()["ai_requests_used_today"]
    res = client.post("/ai/complete", json={"text": "The mitochondria is"})
    assert res.status_code == 200, res.text
    # complete() records usage only after a configured model call. When the
    # provider is absent the request still succeeds with an empty completion
    # and must not consume budget.
    after = client.get("/billing/usage").json()["ai_requests_used_today"]
    if res.json().get("provider"):
        assert after == before + 1
        rows = db_session.execute(select(UsageLedger)).scalars().all()
        assert rows
    else:
        assert after == before


def test_refund_ai_reservation_only_removes_own_row(client, db_session):
    from app.services.billing import refund_ai_reservation, require_ai_budget

    client.get("/billing/entitlements")
    user = db_session.execute(select(User).order_by(User.created_at.asc())).scalars().first()
    require_ai_budget(db_session, user, "/ai/ask")
    own_id = db_session.execute(
        select(UsageLedger.id).where(UsageLedger.user_id == user.id, UsageLedger.endpoint == "/ai/ask")
    ).scalars().first()
    other = UsageLedger(
        user_id=user.id,
        kind="ai_request",
        units=1,
        endpoint="/ai/ask",
        plan="complete",
        metadata_json={"reserved": True},
    )
    db_session.add(other)
    db_session.commit()
    db_session.refresh(other)

    refund_ai_reservation(db_session, user, "/ai/ask")
    remaining = set(
        db_session.execute(
            select(UsageLedger.id).where(UsageLedger.user_id == user.id, UsageLedger.endpoint == "/ai/ask")
        ).scalars().all()
    )
    assert own_id not in remaining
    assert other.id in remaining


def test_billing_requires_auth_in_bearer_mode(client, monkeypatch):
    monkeypatch.setenv("AUTH_MODE", "bearer")
    monkeypatch.setenv("AUTH_JWT_SECRET", "test-secret-012345678901234567890123")
    get_settings.cache_clear()
    denied = client.get("/billing/entitlements")
    assert denied.status_code == 401
    catalog = client.get("/billing/catalog")
    assert catalog.status_code == 200


def test_concurrent_entitlement_reads_start_one_trial(client, db_session):
    first = client.get("/billing/entitlements")
    second = client.get("/billing/entitlements")
    assert first.status_code == 200, first.text
    assert second.status_code == 200, second.text
    assert first.json()["trial_ends_at"] == second.json()["trial_ends_at"]
    rows = db_session.execute(select(Subscription)).scalars().all()
    assert len(rows) == 1


def test_prior_transaction_cannot_be_reclaimed_after_plan_change(client, db_session):
    settings = get_settings()
    first = sign_test_transaction(
        {
            "product_id": settings.apple_iap_calendar_monthly_id,
            "original_transaction_id": "orig-old-calendar",
        },
        settings.billing_test_hmac_secret,
    )
    second = sign_test_transaction(
        {
            "product_id": settings.apple_iap_complete_monthly_id,
            "original_transaction_id": "orig-new-complete",
        },
        settings.billing_test_hmac_secret,
    )
    assert client.post("/billing/storekit/transactions", json={"signed_transaction": first}).status_code == 200
    assert client.post("/billing/storekit/transactions", json={"signed_transaction": second}).status_code == 200

    other = User(email="reclaim@example.com", name="Reclaim")
    db_session.add(other)
    db_session.commit()
    db_session.refresh(other)
    stolen = client.post(
        "/billing/storekit/transactions",
        json={"signed_transaction": first},
        headers={"X-User-Id": str(other.id)},
    )
    assert stolen.status_code == 409


def test_refunded_transaction_is_rejected(client):
    settings = get_settings()
    token = sign_test_transaction(
        {
            "product_id": settings.apple_iap_complete_monthly_id,
            "original_transaction_id": "orig-refunded",
            "refunded": True,
        },
        settings.billing_test_hmac_secret,
    )
    res = client.post("/billing/storekit/transactions", json={"signed_transaction": token})
    assert res.status_code == 400


def test_restore_keeps_highest_plan(client):
    settings = get_settings()
    complete = sign_test_transaction(
        {
            "product_id": settings.apple_iap_complete_yearly_id,
            "original_transaction_id": "orig-restore-complete",
        },
        settings.billing_test_hmac_secret,
    )
    calendar = sign_test_transaction(
        {
            "product_id": settings.apple_iap_calendar_monthly_id,
            "original_transaction_id": "orig-restore-calendar",
        },
        settings.billing_test_hmac_secret,
    )
    res = client.post(
        "/billing/storekit/restore",
        json={"signed_transactions": [complete, calendar]},
    )
    assert res.status_code == 200, res.text
    assert res.json()["plan"] == "complete"


def test_refund_notification_downgrades_plan(client):
    settings = get_settings()
    token = sign_test_transaction(
        {
            "product_id": settings.apple_iap_complete_monthly_id,
            "original_transaction_id": "orig-notify-complete",
        },
        settings.billing_test_hmac_secret,
    )
    granted = client.post("/billing/storekit/transactions", json={"signed_transaction": token})
    assert granted.status_code == 200
    notice = sign_test_transaction(
        {
            "notificationType": "REFUND",
            "original_transaction_id": "orig-notify-complete",
            "product_id": settings.apple_iap_complete_monthly_id,
        },
        settings.billing_test_hmac_secret,
    )
    res = client.post("/billing/storekit/notifications", json={"signedPayload": notice})
    assert res.status_code == 200, res.text
    assert res.json()["updated"] is True
    after = client.get("/billing/entitlements")
    assert after.json()["plan"] == "free"


def test_expired_transaction_cannot_be_granted_again(client):
    settings = get_settings()
    token = sign_test_transaction(
        {
            "product_id": settings.apple_iap_complete_monthly_id,
            "original_transaction_id": "orig-expire-complete",
        },
        settings.billing_test_hmac_secret,
    )
    assert client.post("/billing/storekit/transactions", json={"signed_transaction": token}).status_code == 200
    notice = sign_test_transaction(
        {
            "notificationType": "EXPIRED",
            "original_transaction_id": "orig-expire-complete",
            "product_id": settings.apple_iap_complete_monthly_id,
        },
        settings.billing_test_hmac_secret,
    )
    assert client.post("/billing/storekit/notifications", json={"signedPayload": notice}).json()["updated"] is True
    again = client.post("/billing/storekit/transactions", json={"signed_transaction": token})
    assert again.status_code == 400


def test_restore_skips_expired_higher_plan(client):
    settings = get_settings()
    expired_complete = sign_test_transaction(
        {
            "product_id": settings.apple_iap_complete_yearly_id,
            "original_transaction_id": "orig-expired-complete",
            "expires_at": "2020-01-01T00:00:00+00:00",
        },
        settings.billing_test_hmac_secret,
    )
    active_calendar = sign_test_transaction(
        {
            "product_id": settings.apple_iap_calendar_monthly_id,
            "original_transaction_id": "orig-active-calendar",
            "expires_at": "2099-01-01T00:00:00+00:00",
        },
        settings.billing_test_hmac_secret,
    )
    res = client.post(
        "/billing/storekit/restore",
        json={"signed_transactions": [expired_complete, active_calendar]},
    )
    assert res.status_code == 200, res.text
    assert res.json()["plan"] == "calendar"


def test_old_refund_does_not_downgrade_current_plan(client):
    settings = get_settings()
    old = sign_test_transaction(
        {
            "product_id": settings.apple_iap_calendar_monthly_id,
            "original_transaction_id": "orig-old-plan",
        },
        settings.billing_test_hmac_secret,
    )
    current = sign_test_transaction(
        {
            "product_id": settings.apple_iap_complete_monthly_id,
            "original_transaction_id": "orig-current-plan",
        },
        settings.billing_test_hmac_secret,
    )
    assert client.post("/billing/storekit/transactions", json={"signed_transaction": old}).status_code == 200
    assert client.post("/billing/storekit/transactions", json={"signed_transaction": current}).status_code == 200
    notice = sign_test_transaction(
        {
            "notificationType": "REFUND",
            "original_transaction_id": "orig-old-plan",
            "product_id": settings.apple_iap_calendar_monthly_id,
        },
        settings.billing_test_hmac_secret,
    )
    res = client.post("/billing/storekit/notifications", json={"signedPayload": notice})
    assert res.status_code == 200
    assert res.json()["updated"] is False
    assert client.get("/billing/entitlements").json()["plan"] == "complete"


def test_nested_apple_notification_updates_plan(client):
    settings = get_settings()
    purchase = sign_test_transaction(
        {
            "product_id": settings.apple_iap_complete_monthly_id,
            "original_transaction_id": "orig-nested-complete",
        },
        settings.billing_test_hmac_secret,
    )
    assert client.post("/billing/storekit/transactions", json={"signed_transaction": purchase}).status_code == 200
    nested = sign_test_transaction(
        {
            "product_id": settings.apple_iap_complete_monthly_id,
            "original_transaction_id": "orig-nested-complete",
        },
        settings.billing_test_hmac_secret,
    )
    notice = sign_test_transaction(
        {
            "notificationType": "REFUND",
            "data": {"signedTransactionInfo": nested},
        },
        settings.billing_test_hmac_secret,
    )
    res = client.post("/billing/storekit/notifications", json={"signedPayload": notice})
    assert res.status_code == 200, res.text
    assert res.json()["updated"] is True
    assert client.get("/billing/entitlements").json()["plan"] == "free"


def test_renewal_status_does_not_extend_period(client, db_session):
    settings = get_settings()
    token = sign_test_transaction(
        {
            "product_id": settings.apple_iap_calendar_monthly_id,
            "original_transaction_id": "orig-renew-status",
            "expires_at": "2099-06-01T00:00:00+00:00",
        },
        settings.billing_test_hmac_secret,
    )
    granted = client.post("/billing/storekit/transactions", json={"signed_transaction": token})
    assert granted.status_code == 200
    before = granted.json()["current_period_end"]
    notice = sign_test_transaction(
        {
            "notificationType": "DID_CHANGE_RENEWAL_STATUS",
            "subtype": "AUTO_RENEW_DISABLED",
            "original_transaction_id": "orig-renew-status",
            "product_id": settings.apple_iap_calendar_monthly_id,
        },
        settings.billing_test_hmac_secret,
    )
    res = client.post("/billing/storekit/notifications", json={"signedPayload": notice})
    assert res.status_code == 200, res.text
    after = client.get("/billing/entitlements").json()
    assert after["plan"] == "calendar"
    assert after["current_period_end"] == before
    from app.models.subscription import Subscription
    from app.models.user import User
    from sqlalchemy import select

    user = db_session.execute(select(User).order_by(User.created_at.asc())).scalars().first()
    sub = db_session.execute(select(Subscription).where(Subscription.user_id == user.id)).scalars().first()
    db_session.refresh(sub)
    assert sub.cancel_at_period_end is True


def test_failed_summary_refunds_ai_reservation(client, db_session):
    before = client.get("/billing/usage").json()["ai_requests_used_today"]
    res = client.post("/ai/summaries", json={"resource_ids": []})
    assert res.status_code == 422
    after = client.get("/billing/usage").json()["ai_requests_used_today"]
    assert after == before


def test_production_profile_rejects_test_purchase(monkeypatch, tmp_path, test_database_url, engine):
    monkeypatch.setenv("DATABASE_URL", test_database_url)
    monkeypatch.setenv("STORAGE_ROOT", str(tmp_path / "uploads"))
    monkeypatch.setenv("APP_RUNTIME_PROFILE", "prod")
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("AUTH_MODE", "bearer")
    monkeypatch.setenv("AUTH_JWT_SECRET", "0123456789abcdef0123456789abcdef")
    monkeypatch.setenv("INTEGRATIONS_SECRET", "abcdef0123456789abcdef0123456789")
    monkeypatch.setenv("AUTH_OAUTH_STATE_SECRET", "fedcba9876543210fedcba9876543210")
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example.com")
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "true")
    monkeypatch.setenv("BILLING_MODE", "test")
    get_settings.cache_clear()

    import fakeredis

    fake_redis = fakeredis.FakeStrictRedis(decode_responses=False)
    monkeypatch.setattr("redis.Redis.from_url", lambda *args, **kwargs: fake_redis)
    app = create_app()
    with TestClient(app) as prod_client:
        register = prod_client.post(
            "/auth/register",
            json={"email": "prod-billing@example.com", "password": "password123", "name": "Prod"},
        )
        assert register.status_code == 200, register.text
        token = register.json()["access_token"]
        denied = prod_client.post(
            "/billing/test/purchase",
            json={"product_id": "com.studyflows.app.complete.monthly"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert denied.status_code == 403
        entitlements = prod_client.get(
            "/billing/entitlements",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert entitlements.status_code == 200
        assert entitlements.json()["status"] == "trialing"
