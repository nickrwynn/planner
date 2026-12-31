from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt

from app.core.config import get_settings
from app.models.user import User
from app.services.auth_passwords import mint_access_token
from app.services import canvas_oauth, google_oauth


SECRET = "test-secret-012345678901234567890123"


def _enable_bearer(monkeypatch) -> None:
    monkeypatch.setenv("AUTH_MODE", "bearer")
    monkeypatch.setenv("AUTH_JWT_SECRET", SECRET)
    monkeypatch.setenv("AUTH_JWT_ALGORITHM", "HS256")
    monkeypatch.setenv("INTEGRATIONS_SECRET", "")
    monkeypatch.delenv("AUTH_JWT_ISSUER", raising=False)
    monkeypatch.delenv("AUTH_JWT_AUDIENCE", raising=False)
    get_settings.cache_clear()


def _user(db_session, email: str) -> User:
    user = User(email=email, name="Purpose")
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def test_minted_access_token_has_access_purpose_and_authenticates(client, db_session, monkeypatch):
    _enable_bearer(monkeypatch)
    user = _user(db_session, "purpose-ok@test.dev")
    token = mint_access_token(user_id=str(user.id), settings=get_settings())
    claims = jwt.decode(token, SECRET, algorithms=["HS256"])
    assert claims["purpose"] == "access"

    res = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert res.json()["id"] == str(user.id)

    monkeypatch.setenv("AUTH_MODE", "dev")
    get_settings.cache_clear()


def test_canvas_oauth_state_is_rejected_as_bearer(client, db_session, monkeypatch):
    _enable_bearer(monkeypatch)
    user = _user(db_session, "canvas-state@test.dev")
    state = canvas_oauth.create_oauth_state(
        db=db_session,
        user_id=user.id,
        base_url="https://canvas.tamu.edu",
    )

    res = client.get("/auth/me", headers={"Authorization": f"Bearer {state}"})
    assert res.status_code == 401
    assert res.json()["detail"] == "Invalid bearer token"

    courses = client.get("/courses", headers={"Authorization": f"Bearer {state}"})
    assert courses.status_code == 401

    monkeypatch.setenv("AUTH_MODE", "dev")
    get_settings.cache_clear()


def test_google_oauth_state_is_rejected_as_bearer(client, db_session, monkeypatch):
    _enable_bearer(monkeypatch)
    user = _user(db_session, "google-state-bearer@test.dev")
    state = google_oauth.create_oauth_state(db=db_session, user_id=user.id, return_to="/courses")

    res = client.get("/auth/me", headers={"Authorization": f"Bearer {state}"})
    assert res.status_code == 401
    assert res.json()["detail"] == "Invalid bearer token"

    monkeypatch.setenv("AUTH_MODE", "dev")
    get_settings.cache_clear()


def test_missing_or_foreign_purpose_is_rejected(client, db_session, monkeypatch):
    _enable_bearer(monkeypatch)
    user = _user(db_session, "foreign-purpose@test.dev")
    now = datetime.now(UTC)
    base = {
        "sub": str(user.id),
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=5)).timestamp()),
    }

    missing = jwt.encode(base, SECRET, algorithm="HS256")
    missing_res = client.get("/auth/me", headers={"Authorization": f"Bearer {missing}"})
    assert missing_res.status_code == 401

    foreign = jwt.encode({**base, "purpose": "refresh"}, SECRET, algorithm="HS256")
    foreign_res = client.get("/auth/me", headers={"Authorization": f"Bearer {foreign}"})
    assert foreign_res.status_code == 401

    monkeypatch.setenv("AUTH_MODE", "dev")
    get_settings.cache_clear()


def test_oauth_state_without_persisted_jti_cannot_authenticate(client, db_session, monkeypatch):
    _enable_bearer(monkeypatch)
    user = _user(db_session, "unpersisted-state@test.dev")
    now = datetime.now(UTC)
    forged = jwt.encode(
        {
            "purpose": "canvas_oauth",
            "sub": str(user.id),
            "jti": uuid4().hex,
            "base_url": "https://canvas.tamu.edu",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=15)).timestamp()),
        },
        SECRET,
        algorithm="HS256",
    )
    res = client.get("/courses", headers={"Authorization": f"Bearer {forged}"})
    assert res.status_code == 401

    monkeypatch.setenv("AUTH_MODE", "dev")
    get_settings.cache_clear()
