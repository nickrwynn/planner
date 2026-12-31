from __future__ import annotations

import base64
import hashlib
import hmac
import os

from app.core.config import get_settings


def _derive_key(raw: str) -> bytes:
    return hashlib.sha256(raw.encode("utf-8")).digest()


def _primary_secret() -> str:
    settings = get_settings()
    raw = (settings.integrations_secret or "").strip()
    if raw:
        return raw
    if settings.is_production_profile():
        raise RuntimeError("INTEGRATIONS_SECRET is required in production profile")
    return (settings.auth_jwt_secret or "dev-integrations-secret").strip()


def _legacy_secrets() -> list[str]:
    settings = get_settings()
    values: list[str] = []
    candidates = [settings.integrations_secret, settings.auth_jwt_secret]
    if not settings.is_production_profile():
        candidates.append("dev-integrations-secret")
    for candidate in candidates:
        raw = str(candidate or "").strip()
        if raw and raw not in values:
            values.append(raw)
    return values


def _crypt(data: bytes, key: bytes, nonce: bytes) -> bytes:
    stream = bytearray()
    counter = 0
    while len(stream) < len(data):
        stream.extend(hmac.new(key, nonce + counter.to_bytes(4, "big"), hashlib.sha256).digest())
        counter += 1
    return bytes(a ^ b for a, b in zip(data, stream))


def encrypt_secret(plaintext: str) -> str:
    """Encrypt a short secret for at-rest storage."""
    key = _derive_key(_primary_secret())
    data = plaintext.encode("utf-8")
    nonce = os.urandom(16)
    cipher = _crypt(data, key, nonce)
    mac = hmac.new(key, nonce + cipher, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(nonce + mac + cipher).decode("ascii")


def _decrypt_with_key(token: str, key: bytes) -> str:
    raw = base64.urlsafe_b64decode(token.encode("ascii"))
    if len(raw) < 48:
        raise ValueError("Invalid encrypted token")
    nonce, mac, cipher = raw[:16], raw[16:48], raw[48:]
    expected = hmac.new(key, nonce + cipher, hashlib.sha256).digest()
    if not hmac.compare_digest(mac, expected):
        raise ValueError("Invalid encrypted token MAC")
    return _crypt(cipher, key, nonce).decode("utf-8")


def decrypt_secret(token: str) -> str:
    last_error: Exception | None = None
    for raw in _legacy_secrets():
        try:
            return _decrypt_with_key(token, _derive_key(raw))
        except Exception as exc:  # noqa: BLE001
            last_error = exc
    raise ValueError("Invalid encrypted token") from last_error
