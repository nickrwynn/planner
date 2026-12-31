from __future__ import annotations

import base64
import hashlib
import hmac
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import jwt
from cryptography import x509
from cryptography.hazmat.primitives.asymmetric.ec import ECDSA
from fastapi import HTTPException, status

from app.core.config import Settings

_APPLE_ROOT_PATH = Path(__file__).resolve().parents[1] / "certs" / "AppleRootCA-G3.pem"


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(raw: str) -> bytes:
    padding = "=" * (-len(raw) % 4)
    return base64.urlsafe_b64decode(raw + padding)


def sign_test_transaction(payload: dict[str, Any], secret: str) -> str:
    body = _b64url_encode(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    sig = hmac.new(secret.encode("utf-8"), body.encode("ascii"), hashlib.sha256).hexdigest()
    return f"sftest.{body}.{sig}"


def _verify_test_transaction(token: str, settings: Settings) -> dict[str, Any]:
    parts = token.split(".")
    if len(parts) != 3 or parts[0] != "sftest":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid test transaction")
    _, body, sig = parts
    expected = hmac.new(
        settings.billing_test_hmac_secret.encode("utf-8"),
        body.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(expected, sig):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid test transaction signature")
    try:
        payload = json.loads(_b64url_decode(body).decode("utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid test transaction payload") from exc
    if not isinstance(payload, dict):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid test transaction payload")
    return payload


def _load_apple_root() -> x509.Certificate:
    pem = _APPLE_ROOT_PATH.read_bytes()
    return x509.load_pem_x509_certificate(pem)


def _verify_cert_chain(certs: list[x509.Certificate]) -> None:
    if not certs:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="StoreKit certificate chain missing")
    root = _load_apple_root()
    chain = list(certs)
    if chain[-1].fingerprint(chain[-1].signature_hash_algorithm) != root.fingerprint(root.signature_hash_algorithm):
        chain.append(root)
    now = datetime.now(timezone.utc)
    for cert in chain:
        if cert.not_valid_before_utc > now or cert.not_valid_after_utc < now:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="StoreKit certificate expired")
    for child, parent in zip(chain, chain[1:]):
        try:
            parent.public_key().verify(
                child.signature,
                child.tbs_certificate_bytes,
                ECDSA(child.signature_hash_algorithm),
            )
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="StoreKit certificate chain is invalid",
            ) from exc
    if chain[-1].fingerprint(chain[-1].signature_hash_algorithm) != root.fingerprint(root.signature_hash_algorithm):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="StoreKit certificate is not Apple-rooted")


def _verify_apple_jws(token: str, settings: Settings) -> dict[str, Any]:
    try:
        header = jwt.get_unverified_header(token)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid StoreKit transaction") from exc
    x5c = header.get("x5c")
    alg = str(header.get("alg") or "")
    if alg != "ES256" or not isinstance(x5c, list) or not x5c:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid StoreKit transaction header")
    try:
        certs = [x509.load_der_x509_certificate(base64.b64decode(item)) for item in x5c]
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid StoreKit certificates") from exc
    _verify_cert_chain(certs)
    try:
        claims = jwt.decode(
            token,
            certs[0].public_key(),
            algorithms=["ES256"],
            options={"verify_aud": False},
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="StoreKit signature rejected") from exc
    bundle_id = str(claims.get("bundleId") or claims.get("bid") or "")
    if bundle_id and bundle_id != settings.apple_iap_bundle_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="StoreKit bundle mismatch")
    environment = str(claims.get("environment") or "").lower()
    mode = settings.billing_mode_normalized()
    if mode == "sandbox" and environment and environment not in {"sandbox", "xcode"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="StoreKit environment mismatch")
    if mode == "production" and environment and environment != "production":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="StoreKit environment mismatch")
    return claims


def verify_signed_transaction(token: str, settings: Settings) -> dict[str, Any]:
    raw = (token or "").strip()
    if not raw:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing StoreKit transaction")
    mode = settings.billing_mode_normalized()
    if raw.startswith("sftest."):
        if mode != "test":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Test transactions are disabled outside billing test mode",
            )
        if settings.is_production_profile():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Test purchases are disabled in the production profile",
            )
        return _verify_test_transaction(raw, settings)
    if mode == "test":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Billing test mode accepts signed test transactions only",
        )
    return _verify_apple_jws(raw, settings)


def transaction_product_id(payload: dict[str, Any]) -> str:
    return str(payload.get("productId") or payload.get("product_id") or "").strip()


def transaction_original_id(payload: dict[str, Any]) -> str:
    return str(
        payload.get("originalTransactionId")
        or payload.get("original_transaction_id")
        or payload.get("transactionId")
        or payload.get("transaction_id")
        or ""
    ).strip()


def transaction_expires_at(payload: dict[str, Any]) -> datetime | None:
    raw = payload.get("expiresDate") or payload.get("expires_at") or payload.get("expiresDateMs")
    if raw is None or raw == "":
        return None
    if isinstance(raw, (int, float)) or (isinstance(raw, str) and raw.isdigit()):
        value = int(raw)
        if value > 10_000_000_000:
            value = value / 1000
        return datetime.fromtimestamp(value, tz=timezone.utc)
    text = str(raw).replace("Z", "+00:00")
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed
