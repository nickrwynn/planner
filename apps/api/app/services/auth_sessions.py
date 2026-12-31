from __future__ import annotations

import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.refresh_session import RefreshSession
from app.models.user import User
from app.services.auth_passwords import mint_access_token


def utcnow() -> datetime:
    return datetime.now(UTC)


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _refresh_ttl(settings: Settings) -> timedelta:
    days = max(1, int(getattr(settings, "auth_refresh_ttl_days", None) or 30))
    return timedelta(days=days)


def issue_refresh_session(db: Session, *, user: User, settings: Settings, family_id: str | None = None) -> str:
    raw = secrets.token_urlsafe(48)
    row = RefreshSession(
        user_id=user.id,
        family_id=family_id or uuid4().hex,
        token_hash=hash_refresh_token(raw),
        expires_at=utcnow() + _refresh_ttl(settings),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return raw


def revoke_refresh_family(db: Session, *, family_id: str) -> None:
    db.execute(
        update(RefreshSession)
        .where(RefreshSession.family_id == family_id, RefreshSession.revoked_at.is_(None))
        .values(revoked_at=utcnow())
    )
    db.commit()


def revoke_refresh_token(db: Session, *, raw_token: str | None) -> None:
    if not raw_token:
        return
    row = db.execute(
        select(RefreshSession).where(RefreshSession.token_hash == hash_refresh_token(raw_token))
    ).scalars().first()
    if row is None:
        return
    revoke_refresh_family(db, family_id=row.family_id)


def rotate_refresh_session(
    db: Session,
    *,
    raw_token: str,
    settings: Settings,
) -> tuple[User, str, str]:
    row = db.execute(
        select(RefreshSession).where(RefreshSession.token_hash == hash_refresh_token(raw_token))
    ).scalars().first()
    if row is None:
        raise ValueError("Invalid refresh token")
    now = utcnow()
    expires_at = row.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    if row.revoked_at is not None:
        revoke_refresh_family(db, family_id=row.family_id)
        raise ValueError("Refresh token reuse detected")
    if expires_at <= now:
        row.revoked_at = now
        db.add(row)
        db.commit()
        raise ValueError("Invalid refresh token")

    user = db.get(User, row.user_id)
    if user is None:
        revoke_refresh_family(db, family_id=row.family_id)
        raise ValueError("Unknown user")

    new_raw = secrets.token_urlsafe(48)
    replacement = RefreshSession(
        user_id=user.id,
        family_id=row.family_id,
        token_hash=hash_refresh_token(new_raw),
        expires_at=now + _refresh_ttl(settings),
    )
    db.add(replacement)
    db.flush()
    row.revoked_at = now
    row.replaced_by_id = replacement.id
    db.add(row)
    db.commit()
    access = mint_access_token(user_id=str(user.id), settings=settings)
    return user, access, new_raw


def issue_token_pair(db: Session, *, user: User, settings: Settings) -> tuple[str, str]:
    access = mint_access_token(user_id=str(user.id), settings=settings)
    refresh = issue_refresh_session(db, user=user, settings=settings)
    return access, refresh
