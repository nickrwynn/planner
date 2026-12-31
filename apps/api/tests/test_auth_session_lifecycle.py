from __future__ import annotations

from datetime import UTC, datetime, timedelta

import jwt

from app.core.config import get_settings
from app.models.refresh_session import RefreshSession
from app.services.auth_sessions import hash_refresh_token


SECRET = "test-secret-012345678901234567890123"


def _enable_bearer(monkeypatch) -> None:
    monkeypatch.setenv("AUTH_MODE", "bearer")
    monkeypatch.setenv("AUTH_JWT_SECRET", SECRET)
    monkeypatch.setenv("AUTH_JWT_ALGORITHM", "HS256")
    monkeypatch.delenv("AUTH_JWT_ISSUER", raising=False)
    monkeypatch.delenv("AUTH_JWT_AUDIENCE", raising=False)
    get_settings.cache_clear()


def _register(client, email: str) -> dict:
    res = client.post(
        "/auth/register",
        json={"email": email, "password": "password123", "name": "Lifecycle"},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["access_token"]
    assert body["refresh_token"]
    return body


def test_login_issues_refresh_and_short_access_ttl(client, monkeypatch):
    _enable_bearer(monkeypatch)
    body = _register(client, "lifecycle-login@test.dev")
    claims = jwt.decode(body["access_token"], SECRET, algorithms=["HS256"])
    ttl = int(claims["exp"]) - int(claims["iat"])
    assert ttl <= 3600 + 5
    assert claims["purpose"] == "access"

    login = client.post(
        "/auth/login",
        json={"email": "lifecycle-login@test.dev", "password": "password123"},
    )
    assert login.status_code == 200
    assert login.json()["refresh_token"]
    assert "aos_refresh_token" in login.cookies

    monkeypatch.setenv("AUTH_MODE", "dev")
    get_settings.cache_clear()


def test_refresh_rotates_and_rejects_previous_token(client, db_session, monkeypatch):
    _enable_bearer(monkeypatch)
    body = _register(client, "lifecycle-rotate@test.dev")
    first_refresh = body["refresh_token"]

    rotated = client.post("/auth/refresh", json={"refresh_token": first_refresh})
    assert rotated.status_code == 200, rotated.text
    second_refresh = rotated.json()["refresh_token"]
    assert second_refresh != first_refresh

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {rotated.json()['access_token']}"})
    assert me.status_code == 200

    lost_response_retry = client.post("/auth/refresh", json={"refresh_token": first_refresh})
    assert lost_response_retry.status_code == 200, lost_response_retry.text
    third_refresh = lost_response_retry.json()["refresh_token"]
    assert third_refresh != second_refresh

    reused_after_replacement_used = client.post("/auth/refresh", json={"refresh_token": first_refresh})
    assert reused_after_replacement_used.status_code == 401

    family_rows = db_session.query(RefreshSession).all()
    assert family_rows
    assert all(row.revoked_at is not None for row in family_rows)

    after_reuse = client.post("/auth/refresh", json={"refresh_token": third_refresh})
    assert after_reuse.status_code == 401

    monkeypatch.setenv("AUTH_MODE", "dev")
    get_settings.cache_clear()


def test_logout_revokes_refresh_token(client, monkeypatch):
    _enable_bearer(monkeypatch)
    body = _register(client, "lifecycle-logout@test.dev")
    refresh = body["refresh_token"]

    logout = client.post("/auth/logout", json={"refresh_token": refresh})
    assert logout.status_code == 200

    rejected = client.post("/auth/refresh", json={"refresh_token": refresh})
    assert rejected.status_code == 401

    monkeypatch.setenv("AUTH_MODE", "dev")
    get_settings.cache_clear()


def test_refresh_cookie_can_restore_session(client, monkeypatch):
    _enable_bearer(monkeypatch)
    _register(client, "lifecycle-cookie@test.dev")
    restored = client.post("/auth/refresh")
    assert restored.status_code == 200, restored.text
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {restored.json()['access_token']}"})
    assert me.status_code == 200
    assert me.json()["email"] == "lifecycle-cookie@test.dev"

    monkeypatch.setenv("AUTH_MODE", "dev")
    get_settings.cache_clear()


def test_concurrent_refresh_rotation_allows_only_one_winner(client, db_session, monkeypatch):
    _enable_bearer(monkeypatch)
    body = _register(client, "lifecycle-concurrent@test.dev")
    refresh = body["refresh_token"]

    first = client.post("/auth/refresh", json={"refresh_token": refresh})
    second = client.post("/auth/refresh", json={"refresh_token": refresh})
    statuses = sorted([first.status_code, second.status_code])
    assert statuses == [200, 200]
    tokens = {first.json()["refresh_token"], second.json()["refresh_token"]}
    assert len(tokens) == 2

    live = [row for row in db_session.query(RefreshSession).all() if row.revoked_at is None]
    assert len(live) == 1

    monkeypatch.setenv("AUTH_MODE", "dev")
    get_settings.cache_clear()


def test_expired_refresh_token_is_rejected(client, db_session, monkeypatch):
    _enable_bearer(monkeypatch)
    body = _register(client, "lifecycle-expired@test.dev")
    row = (
        db_session.query(RefreshSession)
        .filter(RefreshSession.token_hash == hash_refresh_token(body["refresh_token"]))
        .one()
    )
    row.expires_at = datetime.now(UTC) - timedelta(minutes=1)
    db_session.add(row)
    db_session.commit()

    rejected = client.post("/auth/refresh", json={"refresh_token": body["refresh_token"]})
    assert rejected.status_code == 401

    monkeypatch.setenv("AUTH_MODE", "dev")
    get_settings.cache_clear()
