from __future__ import annotations

from app.core.config import get_settings
from app.models.user import User
from app.services.auth_passwords import verify_password


def _enable_bearer(monkeypatch) -> None:
    monkeypatch.setenv("AUTH_MODE", "bearer")
    monkeypatch.setenv("AUTH_JWT_SECRET", "test-secret-012345678901234567890123")
    monkeypatch.setenv("AUTH_JWT_ALGORITHM", "HS256")
    monkeypatch.delenv("AUTH_JWT_ISSUER", raising=False)
    monkeypatch.delenv("AUTH_JWT_AUDIENCE", raising=False)
    get_settings.cache_clear()


def _enable_production(monkeypatch) -> None:
    _enable_bearer(monkeypatch)
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("APP_RUNTIME_PROFILE", "prod")
    get_settings.cache_clear()


def test_production_register_cannot_claim_passwordless_account(client, db_session, monkeypatch):
    seed = User(email="claim-me@test.dev", name="Preserved", password_hash=None)
    db_session.add(seed)
    db_session.commit()
    db_session.refresh(seed)
    seed_id = seed.id

    _enable_production(monkeypatch)
    res = client.post(
        "/auth/register",
        json={"email": "claim-me@test.dev", "password": "password123", "name": "Attacker"},
    )
    assert res.status_code == 409, res.text
    assert "access_token" not in res.json()

    db_session.refresh(seed)
    preserved = db_session.get(User, seed_id)
    assert preserved is not None
    assert preserved.email == "claim-me@test.dev"
    assert preserved.name == "Preserved"
    assert preserved.password_hash is None

    monkeypatch.setenv("APP_ENV", "dev")
    monkeypatch.setenv("APP_RUNTIME_PROFILE", "dev")
    monkeypatch.setenv("AUTH_MODE", "dev")
    get_settings.cache_clear()


def test_production_passwordless_login_does_not_advertise_claim(client, db_session, monkeypatch):
    seed = User(email="nopass@test.dev", name="No Pass", password_hash=None)
    db_session.add(seed)
    db_session.commit()

    _enable_production(monkeypatch)
    res = client.post(
        "/auth/login",
        json={"email": "nopass@test.dev", "password": "password123"},
    )
    assert res.status_code == 401
    detail = str(res.json().get("detail") or "")
    assert "claim" not in detail.lower()
    assert "access_token" not in res.json()

    monkeypatch.setenv("APP_ENV", "dev")
    monkeypatch.setenv("APP_RUNTIME_PROFILE", "dev")
    monkeypatch.setenv("AUTH_MODE", "dev")
    get_settings.cache_clear()


def test_non_production_register_still_claims_seed_user(client, db_session, monkeypatch):
    seed = User(email="dev-claim@example.com", name="Dev User", password_hash=None)
    db_session.add(seed)
    db_session.commit()

    _enable_bearer(monkeypatch)
    monkeypatch.setenv("APP_ENV", "dev")
    monkeypatch.setenv("APP_RUNTIME_PROFILE", "dev")
    get_settings.cache_clear()

    res = client.post(
        "/auth/register",
        json={"email": "dev-claim@example.com", "password": "password123", "name": "Nick"},
    )
    assert res.status_code == 200, res.text
    db_session.refresh(seed)
    assert seed.password_hash
    assert verify_password("password123", seed.password_hash)

    monkeypatch.setenv("AUTH_MODE", "dev")
    get_settings.cache_clear()
