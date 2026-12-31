from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.models.oauth_state import OAuthState


def utcnow() -> datetime:
    return datetime.now(UTC)


def record_oauth_state(
    db: Session,
    *,
    jti: str,
    purpose: str,
    user_id: UUID,
    expires_at: datetime,
) -> None:
    db.add(
        OAuthState(
            jti=jti,
            purpose=purpose,
            user_id=user_id,
            expires_at=expires_at,
        )
    )
    db.commit()


def consume_oauth_state(db: Session, *, jti: str, purpose: str) -> bool:
    now = utcnow()
    result = db.execute(
        update(OAuthState)
        .where(
            OAuthState.jti == jti,
            OAuthState.purpose == purpose,
            OAuthState.consumed_at.is_(None),
            OAuthState.expires_at > now,
        )
        .values(consumed_at=now)
    )
    db.commit()
    return int(result.rowcount or 0) == 1
