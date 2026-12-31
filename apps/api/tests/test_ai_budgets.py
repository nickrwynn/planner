from __future__ import annotations

from app.core.config import get_settings
from app.models.user import User


class _Fake:
    content = "budgeted answer"
    provider = "cursor"
    model_name = "auto"
    input_tokens = 3
    output_tokens = 2
    total_tokens = 5


def _mk_user(db_session, email: str) -> User:
    user = User(email=email, name=email.split("@", 1)[0])
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def test_daily_request_cap_fail_closed(client, db_session, monkeypatch):
    user = _mk_user(db_session, "cap-user@test.dev")
    headers = {"X-User-Id": str(user.id)}
    monkeypatch.setenv("AI_FREE_TIER_DAILY_REQUEST_CAP", "1")
    get_settings.cache_clear()
    monkeypatch.setattr("app.api.routes.ai.is_llm_configured", lambda: True)
    monkeypatch.setattr("app.api.routes.ai.chat_completion", lambda **kwargs: _Fake())

    first = client.post("/ai/ask", json={"message": "first"}, headers=headers)
    assert first.status_code == 200
    second = client.post("/ai/ask", json={"message": "second"}, headers=headers)
    assert second.status_code == 429
    usage = client.get("/ai/usage", headers=headers)
    assert usage.status_code == 200
    body = usage.json()
    assert body["daily_requests"] >= 1
    assert body["caps"]["daily_requests"] == 1
    assert "TODO" in body["caps"]["todo"] or "not owner-approved" in body["caps"]["todo"]
    get_settings.cache_clear()


def test_usage_ledger_records_tokens(client, db_session, monkeypatch):
    user = _mk_user(db_session, "ledger-user@test.dev")
    headers = {"X-User-Id": str(user.id)}
    monkeypatch.setattr("app.api.routes.ai.is_llm_configured", lambda: True)
    monkeypatch.setattr("app.api.routes.ai.chat_completion", lambda **kwargs: _Fake())
    res = client.post("/ai/ask", json={"message": "ledger"}, headers=headers)
    assert res.status_code == 200
    usage = client.get("/ai/usage", headers=headers).json()
    assert usage["daily_tokens"] >= 5
    assert usage["plan"] == "free"


def test_failed_reserved_ask_counts_toward_request_cap(client, db_session, monkeypatch):
    user = _mk_user(db_session, "failed-ask@test.dev")
    headers = {"X-User-Id": str(user.id)}
    monkeypatch.setenv("AI_FREE_TIER_DAILY_REQUEST_CAP", "1")
    get_settings.cache_clear()
    monkeypatch.setattr("app.api.routes.ai.is_llm_configured", lambda: True)

    def _boom(**kwargs):
        raise RuntimeError("provider timeout")

    monkeypatch.setattr("app.api.routes.ai.chat_completion", _boom)
    first = client.post(
        "/ai/ask",
        json={"message": "first", "allow_general_knowledge": True},
        headers=headers,
    )
    assert first.status_code == 200
    usage = client.get("/ai/usage", headers=headers).json()
    assert usage["daily_requests"] >= 1
    second = client.post(
        "/ai/ask",
        json={"message": "second", "allow_general_knowledge": True},
        headers=headers,
    )
    assert second.status_code == 429
    get_settings.cache_clear()


def test_completed_request_token_cap_is_enforced(client, db_session, monkeypatch):
    user = _mk_user(db_session, "token-cap@test.dev")
    headers = {"X-User-Id": str(user.id)}
    monkeypatch.setenv("AI_MAX_TOKENS_PER_REQUEST", "4")
    get_settings.cache_clear()
    monkeypatch.setattr("app.api.routes.ai.is_llm_configured", lambda: True)
    monkeypatch.setattr("app.api.routes.ai.chat_completion", lambda **kwargs: _Fake())
    res = client.post(
        "/ai/ask",
        json={"message": "too many tokens", "allow_general_knowledge": True},
        headers=headers,
    )
    assert res.status_code == 429
    usage = client.get("/ai/usage", headers=headers).json()
    assert usage["daily_tokens"] >= 5
    get_settings.cache_clear()
