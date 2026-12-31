from __future__ import annotations

import pytest

from app.core.config import get_settings
from app.models.user import User
from app.services import canvas_oauth, google_oauth
from app.services.canvas_client import CanvasAPIError
from app.services.google_oauth import GoogleAPIError


def test_canvas_oauth_state_is_single_use(db_session, monkeypatch):
    monkeypatch.setenv("AUTH_JWT_SECRET", "test-secret-012345678901234567890123")
    monkeypatch.setenv("INTEGRATIONS_SECRET", "")
    get_settings.cache_clear()

    user = User(email="canvas-single@test.dev", name="Canvas Single")
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    state = canvas_oauth.create_oauth_state(
        db=db_session,
        user_id=user.id,
        base_url="https://canvas.tamu.edu",
    )
    first = canvas_oauth.parse_oauth_state(state, db=db_session)
    assert first["sub"] == str(user.id)

    with pytest.raises(CanvasAPIError, match="Invalid or expired OAuth state"):
        canvas_oauth.parse_oauth_state(state, db=db_session)

    get_settings.cache_clear()


def test_google_oauth_state_is_single_use(db_session, monkeypatch):
    monkeypatch.setenv("AUTH_JWT_SECRET", "test-secret-012345678901234567890123")
    monkeypatch.setenv("INTEGRATIONS_SECRET", "")
    get_settings.cache_clear()

    user = User(email="google-single@test.dev", name="Google Single")
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    state = google_oauth.create_oauth_state(db=db_session, user_id=user.id, return_to="/courses")
    first = google_oauth.parse_oauth_state(state, db=db_session)
    assert first["sub"] == str(user.id)

    with pytest.raises(GoogleAPIError, match="Invalid or expired OAuth state"):
        google_oauth.parse_oauth_state(state, db=db_session)

    get_settings.cache_clear()


def test_canvas_oauth_callback_replay_is_rejected(client, db_session, monkeypatch):
    monkeypatch.setenv("CANVAS_OAUTH_CLIENT_ID", "cid-123")
    monkeypatch.setenv("CANVAS_OAUTH_CLIENT_SECRET", "csec-456")
    monkeypatch.setenv("CANVAS_OAUTH_SUCCESS_URL", "http://localhost:3000/courses?canvas=connected")
    monkeypatch.setenv("CANVAS_OAUTH_FAILURE_URL", "http://localhost:3000/courses?canvas=error")
    monkeypatch.setenv("AUTH_JWT_SECRET", "test-secret-for-integrations-unit")
    get_settings.cache_clear()

    user = db_session.query(User).order_by(User.created_at.asc()).first()
    if user is None:
        user = User(email="dev@example.com", name="Dev User")
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)

    start = client.post("/integrations/canvas/oauth/start", json={"base_url": "https://canvas.tamu.edu"})
    assert start.status_code == 200, start.text
    state = start.json()["state"]

    import httpx

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/login/oauth2/token"):
            return httpx.Response(
                200,
                json={
                    "access_token": "access-abc",
                    "refresh_token": "refresh-xyz",
                    "expires_in": 3600,
                    "user": {"id": 42, "name": "Jimi"},
                    "token_type": "Bearer",
                },
            )
        if request.url.path.endswith("/api/v1/users/self"):
            return httpx.Response(200, json={"id": 42, "name": "Jimi"})
        return httpx.Response(404, json={"error": "missing"})

    transport = httpx.MockTransport(handler)

    class PatchedClient(httpx.Client):
        def __init__(self, *args, **kwargs):
            kwargs["transport"] = transport
            super().__init__(*args, **kwargs)

    monkeypatch.setattr("app.services.canvas_oauth.httpx.Client", PatchedClient)
    monkeypatch.setattr("app.services.canvas_client.httpx.Client", PatchedClient)

    first = client.get(
        "/integrations/canvas/oauth/callback",
        params={"code": "auth-code", "state": state},
        follow_redirects=False,
    )
    assert first.status_code == 302
    assert "canvas=connected" in first.headers["location"]

    replay = client.get(
        "/integrations/canvas/oauth/callback",
        params={"code": "auth-code", "state": state},
        follow_redirects=False,
    )
    assert replay.status_code == 302
    assert "canvas=error" in replay.headers["location"]
    get_settings.cache_clear()
