from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt

from app.core.config import get_settings
from app.models.user import User
from app.services.auth_passwords import mint_access_token


def _enable_bearer(monkeypatch) -> None:
    monkeypatch.setenv("AUTH_MODE", "bearer")
    monkeypatch.setenv("AUTH_JWT_SECRET", "test-secret-012345678901234567890123")
    monkeypatch.setenv("AUTH_JWT_ALGORITHM", "HS256")
    monkeypatch.delenv("AUTH_JWT_ISSUER", raising=False)
    monkeypatch.delenv("AUTH_JWT_AUDIENCE", raising=False)
    get_settings.cache_clear()


def test_auth_me_accepts_valid_token(client, db_session, monkeypatch):
    _enable_bearer(monkeypatch)
    user = User(email="session@test.dev", name="Session")
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    token = mint_access_token(user_id=str(user.id), settings=get_settings())

    res = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert res.json()["email"] == "session@test.dev"
    assert res.json()["id"] == str(user.id)

    monkeypatch.setenv("AUTH_MODE", "dev")
    get_settings.cache_clear()


def test_auth_me_rejects_missing_token(client, monkeypatch):
    _enable_bearer(monkeypatch)
    res = client.get("/auth/me")
    assert res.status_code == 401
    assert res.json()["detail"] == "Missing bearer token"
    monkeypatch.setenv("AUTH_MODE", "dev")
    get_settings.cache_clear()


def test_auth_me_rejects_invalid_token(client, monkeypatch):
    _enable_bearer(monkeypatch)
    res = client.get("/auth/me", headers={"Authorization": "Bearer not-a-jwt"})
    assert res.status_code == 401
    assert res.json()["detail"] == "Invalid bearer token"
    monkeypatch.setenv("AUTH_MODE", "dev")
    get_settings.cache_clear()


def test_auth_me_rejects_expired_token(client, db_session, monkeypatch):
    _enable_bearer(monkeypatch)
    user = User(email="expired@test.dev", name="Expired")
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    now = datetime.now(UTC)
    token = jwt.encode(
        {
            "sub": str(user.id),
            "purpose": "access",
            "iat": int((now - timedelta(hours=2)).timestamp()),
            "exp": int((now - timedelta(minutes=1)).timestamp()),
        },
        "test-secret-012345678901234567890123",
        algorithm="HS256",
    )
    res = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 401
    assert res.json()["detail"] == "Invalid bearer token"
    monkeypatch.setenv("AUTH_MODE", "dev")
    get_settings.cache_clear()


def test_auth_me_rejects_deleted_user(client, db_session, monkeypatch):
    _enable_bearer(monkeypatch)
    missing_id = uuid4()
    token = mint_access_token(user_id=str(missing_id), settings=get_settings())
    res = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 401
    assert res.json()["detail"] == "Unknown user"
    monkeypatch.setenv("AUTH_MODE", "dev")
    get_settings.cache_clear()


def test_wrong_password_does_not_mint_session(client, db_session, monkeypatch):
    _enable_bearer(monkeypatch)
    reg = client.post(
        "/auth/register",
        json={"email": "wrong-pass@test.dev", "password": "password123", "name": "Wrong"},
    )
    assert reg.status_code == 200, reg.text
    bad = client.post(
        "/auth/login",
        json={"email": "wrong-pass@test.dev", "password": "not-the-password"},
    )
    assert bad.status_code == 401
    assert "access_token" not in bad.json()
    monkeypatch.setenv("AUTH_MODE", "dev")
    get_settings.cache_clear()
