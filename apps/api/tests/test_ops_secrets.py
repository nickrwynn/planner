from __future__ import annotations

import base64
import hashlib
import hmac
import os
from pathlib import Path

import jwt
import pytest

from app.core.config import get_settings
from app.main import create_app
from app.models.user import User
from app.services.canvas_oauth import create_oauth_state, parse_oauth_state
from app.services.secret_crypto import decrypt_secret, encrypt_secret


def _legacy_encrypt(plaintext: str, raw_secret: str) -> str:
    key = hashlib.sha256(raw_secret.encode("utf-8")).digest()
    data = plaintext.encode("utf-8")
    nonce = os.urandom(16)
    stream = bytearray()
    counter = 0
    while len(stream) < len(data):
        stream.extend(hmac.new(key, nonce + counter.to_bytes(4, "big"), hashlib.sha256).digest())
        counter += 1
    cipher = bytes(a ^ b for a, b in zip(data, stream))
    mac = hmac.new(key, nonce + cipher, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(nonce + mac + cipher).decode("ascii")


def test_encrypt_decrypt_uses_dedicated_integrations_secret(monkeypatch):
    monkeypatch.setenv("AUTH_JWT_SECRET", "jwt-secret-aaaaaaaaaaaaaaaaaaaaaaaa")
    monkeypatch.setenv("INTEGRATIONS_SECRET", "integrations-secret-bbbbbbbbbbbbbbbb")
    get_settings.cache_clear()
    token = encrypt_secret("canvas-pat")
    assert decrypt_secret(token) == "canvas-pat"
    get_settings.cache_clear()


def test_production_decrypt_does_not_use_dev_integrations_secret(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("APP_RUNTIME_PROFILE", "prod")
    monkeypatch.setenv("AUTH_JWT_SECRET", "jwt-secret-aaaaaaaaaaaaaaaaaaaaaaaa")
    monkeypatch.setenv("INTEGRATIONS_SECRET", "integrations-secret-bbbbbbbbbbbbbbbb")
    get_settings.cache_clear()
    token = _legacy_encrypt("should-not-open", "dev-integrations-secret")
    with pytest.raises(ValueError, match="Invalid encrypted token"):
        decrypt_secret(token)
    get_settings.cache_clear()


def test_decrypt_reads_legacy_jwt_encrypted_credentials(monkeypatch):
    jwt_secret = "jwt-secret-aaaaaaaaaaaaaaaaaaaaaaaa"
    monkeypatch.setenv("AUTH_JWT_SECRET", jwt_secret)
    monkeypatch.setenv("INTEGRATIONS_SECRET", "integrations-secret-bbbbbbbbbbbbbbbb")
    get_settings.cache_clear()
    legacy = _legacy_encrypt("legacy-canvas-token", jwt_secret)
    assert decrypt_secret(legacy) == "legacy-canvas-token"
    get_settings.cache_clear()


def test_oauth_state_uses_dedicated_secret(db_session, monkeypatch):
    monkeypatch.setenv("APP_ENV", "dev")
    monkeypatch.setenv("APP_RUNTIME_PROFILE", "dev")
    monkeypatch.setenv("AUTH_JWT_SECRET", "jwt-secret-aaaaaaaaaaaaaaaaaaaaaaaa")
    monkeypatch.setenv("INTEGRATIONS_SECRET", "integrations-secret-bbbbbbbbbbbbbbbb")
    monkeypatch.setenv("AUTH_OAUTH_STATE_SECRET", "oauth-state-secret-cccccccccccccccc")
    get_settings.cache_clear()

    user = User(email="oauth-secret@test.dev", name="OAuth Secret")
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    state = create_oauth_state(db=db_session, user_id=user.id, base_url="https://canvas.tamu.edu")
    parse_oauth_state(state, db=db_session)
    with pytest.raises(Exception):
        jwt.decode(state, "jwt-secret-aaaaaaaaaaaaaaaaaaaaaaaa", algorithms=["HS256"])
    get_settings.cache_clear()


def _set_valid_prod_env(monkeypatch) -> None:
    monkeypatch.setenv("APP_RUNTIME_PROFILE", "prod")
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("AUTH_MODE", "bearer")
    monkeypatch.setenv("AUTH_JWT_SECRET", "0123456789abcdef0123456789abcdef")
    monkeypatch.setenv("INTEGRATIONS_SECRET", "abcdef0123456789abcdef0123456789")
    monkeypatch.setenv("AUTH_OAUTH_STATE_SECRET", "fedcba9876543210fedcba9876543210")
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example.com")
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "true")


def test_prod_rejects_missing_integrations_secret(monkeypatch):
    _set_valid_prod_env(monkeypatch)
    monkeypatch.setenv("INTEGRATIONS_SECRET", "")
    get_settings.cache_clear()
    with pytest.raises(RuntimeError, match="INTEGRATIONS_SECRET must be a strong secret"):
        create_app()
    get_settings.cache_clear()


def test_prod_rejects_shared_jwt_and_integrations_secret(monkeypatch):
    _set_valid_prod_env(monkeypatch)
    monkeypatch.setenv("INTEGRATIONS_SECRET", "0123456789abcdef0123456789abcdef")
    get_settings.cache_clear()
    with pytest.raises(RuntimeError, match="INTEGRATIONS_SECRET must be distinct"):
        create_app()
    get_settings.cache_clear()


def test_prod_rejects_shared_oauth_state_secret(monkeypatch):
    _set_valid_prod_env(monkeypatch)
    monkeypatch.setenv("AUTH_OAUTH_STATE_SECRET", "abcdef0123456789abcdef0123456789")
    get_settings.cache_clear()
    with pytest.raises(RuntimeError, match="AUTH_OAUTH_STATE_SECRET must be distinct"):
        create_app()
    get_settings.cache_clear()


def _repo_root() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "docker-compose.yml").is_file() and (parent / "scripts").is_dir():
            return parent
    pytest.skip("repository files are not mounted in the API container")


def test_compose_and_deploy_persist_separated_secrets():
    root = _repo_root()
    compose = (root / "docker-compose.yml").read_text(encoding="utf-8")
    deploy = (root / "scripts" / "lightsail-remote-deploy.sh").read_text(encoding="utf-8")
    assert "AUTH_JWT_TTL_HOURS:" in compose
    assert "INTEGRATIONS_SECRET:" in compose
    assert "AUTH_OAUTH_STATE_SECRET:" in compose
    assert "AUTH_OAUTH_STATE_SECRET=" in deploy
    assert "read_env_value INTEGRATIONS_SECRET" in deploy
    assert "read_env_value AUTH_OAUTH_STATE_SECRET" in deploy
    workflow = (root / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "INTEGRATIONS_SECRET=${INTEGRATIONS}" in workflow
    assert "AUTH_OAUTH_STATE_SECRET=${OAUTH_STATE}" in workflow
