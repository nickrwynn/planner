from __future__ import annotations

import base64
import hashlib
import hmac
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import get_settings

_V2_PREFIX = "v2:"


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


def _legacy_crypt(data: bytes, key: bytes, nonce: bytes) -> bytes:
    stream = bytearray()
    counter = 0
    while len(stream) < len(data):
        stream.extend(hmac.new(key, nonce + counter.to_bytes(4, "big"), hashlib.sha256).digest())
        counter += 1
    return bytes(a ^ b for a, b in zip(data, stream))


def encrypt_secret(plaintext: str) -> str:
    """Encrypt a short secret with AES-GCM."""
    key = _derive_key(_primary_secret())
    nonce = os.urandom(12)
    cipher = AESGCM(key).encrypt(nonce, plaintext.encode("utf-8"), None)
    return _V2_PREFIX + base64.urlsafe_b64encode(nonce + cipher).decode("ascii")


def _decrypt_v2(token: str, key: bytes) -> str:
    raw = base64.urlsafe_b64decode(token[len(_V2_PREFIX) :].encode("ascii"))
    if len(raw) < 13:
        raise ValueError("Invalid encrypted token")
    nonce, cipher = raw[:12], raw[12:]
    return AESGCM(key).decrypt(nonce, cipher, None).decode("utf-8")


def _decrypt_legacy(token: str, key: bytes) -> str:
    raw = base64.urlsafe_b64decode(token.encode("ascii"))
    if len(raw) < 48:
        raise ValueError("Invalid encrypted token")
    nonce, mac, cipher = raw[:16], raw[16:48], raw[48:]
    expected = hmac.new(key, nonce + cipher, hashlib.sha256).digest()
    if not hmac.compare_digest(mac, expected):
        raise ValueError("Invalid encrypted token MAC")
    return _legacy_crypt(cipher, key, nonce).decode("utf-8")


def decrypt_secret(token: str) -> str:
    last_error: Exception | None = None
    for raw in _legacy_secrets():
        key = _derive_key(raw)
        try:
            if str(token).startswith(_V2_PREFIX):
                return _decrypt_v2(token, key)
            return _decrypt_legacy(token, key)
        except Exception as exc:  # noqa: BLE001
            last_error = exc
    raise ValueError("Invalid encrypted token") from last_error
