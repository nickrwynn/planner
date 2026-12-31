from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_from_request
from app.core.config import get_settings
from app.models.user import User
from app.services.auth_passwords import hash_password, verify_password
from app.services.auth_sessions import issue_token_pair, revoke_refresh_token, rotate_refresh_session
from app.services.billing import start_trial_if_needed

router = APIRouter(prefix="/auth", tags=["auth"])

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
REFRESH_COOKIE = "aos_refresh_token"


class AuthCredentials(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=8, max_length=200)
    name: str | None = Field(default=None, max_length=200)


class AuthUserOut(BaseModel):
    id: str
    email: str
    name: str | None = None


class AuthTokenOut(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: AuthUserOut


class RefreshRequest(BaseModel):
    refresh_token: str | None = None


def _normalize_email(email: str) -> str:
    return email.strip().lower()


def _user_out(user: User) -> AuthUserOut:
    return AuthUserOut(id=str(user.id), email=user.email, name=user.name)


def _set_refresh_cookie(response: Response, token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=REFRESH_COOKIE,
        value=token,
        httponly=True,
        secure=settings.is_production_profile(),
        samesite="lax",
        max_age=max(1, int(settings.auth_refresh_ttl_days)) * 86400,
        path="/",
    )


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(key=REFRESH_COOKIE, path="/")


def _token_response(response: Response, *, access: str, refresh: str, user: User) -> AuthTokenOut:
    _set_refresh_cookie(response, refresh)
    return AuthTokenOut(access_token=access, refresh_token=refresh, user=_user_out(user))


def _presented_refresh(request: Request, payload: RefreshRequest | None = None) -> str | None:
    if payload and payload.refresh_token and payload.refresh_token.strip():
        return payload.refresh_token.strip()
    cookie = request.cookies.get(REFRESH_COOKIE)
    if cookie and cookie.strip():
        return cookie.strip()
    return None


@router.post("/register", response_model=AuthTokenOut)
def register(payload: AuthCredentials, response: Response, db: Session = Depends(get_db_from_request)):
    email = _normalize_email(payload.email)
    if not _EMAIL_RE.match(email):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid email")
    password = payload.password
    if len(password) < 8:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Password must be at least 8 characters")

    existing = db.execute(select(User).where(User.email == email)).scalars().first()
    settings = get_settings()

    if existing is not None:
        # Production must not let an unauthenticated register claim a passwordless row.
        if existing.password_hash or settings.is_production_profile():
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Account already exists — sign in instead")
        existing.password_hash = hash_password(password)
        if payload.name and payload.name.strip():
            existing.name = payload.name.strip()
        db.add(existing)
        db.commit()
        db.refresh(existing)
        start_trial_if_needed(db, existing, settings)
        access, refresh = issue_token_pair(db, user=existing, settings=settings)
        return _token_response(response, access=access, refresh=refresh, user=existing)

    user = User(
        email=email,
        name=(payload.name or "").strip() or email.split("@", 1)[0],
        password_hash=hash_password(password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    start_trial_if_needed(db, user, settings)
    access, refresh = issue_token_pair(db, user=user, settings=settings)
    return _token_response(response, access=access, refresh=refresh, user=user)


@router.post("/login", response_model=AuthTokenOut)
def login(payload: AuthCredentials, response: Response, db: Session = Depends(get_db_from_request)):
    email = _normalize_email(payload.email)
    user = db.execute(select(User).where(User.email == email)).scalars().first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No account with that email — create an account first (or point the app at your hosted API)",
        )
    if not user.password_hash:
        settings = get_settings()
        detail = (
            "This account cannot sign in until an authorized recovery sets a password"
            if settings.is_production_profile()
            else "This account has no password yet — use Create account to claim it"
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=detail,
        )
    if not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect password")
    settings = get_settings()
    access, refresh = issue_token_pair(db, user=user, settings=settings)
    return _token_response(response, access=access, refresh=refresh, user=user)


@router.post("/refresh", response_model=AuthTokenOut)
def refresh(
    request: Request,
    response: Response,
    payload: RefreshRequest | None = None,
    db: Session = Depends(get_db_from_request),
):
    raw = _presented_refresh(request, payload)
    if not raw:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
    settings = get_settings()
    try:
        user, access, new_refresh = rotate_refresh_session(db, raw_token=raw, settings=settings)
    except ValueError as exc:
        _clear_refresh_cookie(response)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token") from exc
    return _token_response(response, access=access, refresh=new_refresh, user=user)


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    payload: RefreshRequest | None = None,
    db: Session = Depends(get_db_from_request),
):
    revoke_refresh_token(db, raw_token=_presented_refresh(request, payload))
    _clear_refresh_cookie(response)
    return {"ok": True}


@router.get("/me", response_model=AuthUserOut)
def me(user: User = Depends(get_current_user)):
    return _user_out(user)
