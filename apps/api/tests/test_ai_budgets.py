from __future__ import annotations

import pytest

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


def test_handwriting_cap_rejection_keeps_spent_tokens(client, db_session, monkeypatch):
    user = _mk_user(db_session, "handwriting-cap@test.dev")
    headers = {"X-User-Id": str(user.id)}
    monkeypatch.setenv("AI_MAX_TOKENS_PER_REQUEST", "4")
    get_settings.cache_clear()
    monkeypatch.setattr("app.api.routes.ai.is_llm_configured", lambda: True)

    class _Fake:
        content = '{"text":"hello"}'
        provider = "cursor"
        model_name = "auto"
        input_tokens = 3
        output_tokens = 2
        total_tokens = 5

    monkeypatch.setattr("app.api.routes.ai.recognize_handwriting", lambda **kwargs: _Fake())
    res = client.post(
        "/ai/handwriting",
        json={"image_base64": "aGVsbG8gd29ybGQ=", "mode": "text"},
        headers=headers,
    )
    assert res.status_code == 429
    usage = client.get("/ai/usage", headers=headers).json()
    assert usage["daily_tokens"] >= 5
    get_settings.cache_clear()


def test_summary_cap_rejection_discards_artifact(client, db_session, monkeypatch):
    user = _mk_user(db_session, "summary-cap@test.dev")
    headers = {"X-User-Id": str(user.id)}
    monkeypatch.setenv("AI_MAX_TOKENS_PER_REQUEST", "4")
    get_settings.cache_clear()
    monkeypatch.setattr("app.api.routes.ai.is_llm_configured", lambda: True)

    class _Fake:
        content = "summary"
        provider = "cursor"
        model_name = "auto"
        input_tokens = 3
        output_tokens = 2
        total_tokens = 5

    def _generate(db, **kwargs):
        from app.ai.context import get_ai_context
        from app.models.study_artifact import StudyArtifact

        art = StudyArtifact(
            user_id=kwargs["user_id"],
            artifact_type="summary",
            title="Over cap",
            content_json={"sections": []},
        )
        db.add(art)
        db.commit()
        db.refresh(art)
        ctx = get_ai_context()
        if ctx is not None:
            ctx.last_llm = _Fake()
        return art

    monkeypatch.setattr("app.api.routes.ai.generate_summary", _generate)
    course = client.post("/courses", json={"name": "Cap Course"}, headers=headers).json()
    resource = client.post(
        "/resources",
        json={"title": "Notes", "course_id": course["id"], "resource_type": "note"},
        headers=headers,
    ).json()
    res = client.post(
        "/ai/summaries",
        json={"resource_ids": [resource["id"]], "title": "Over cap"},
        headers=headers,
    )
    assert res.status_code == 429
    listed = client.get("/ai/artifacts", headers=headers).json()
    assert listed == []
    usage = client.get("/ai/usage", headers=headers).json()
    assert usage["daily_tokens"] >= 5
    get_settings.cache_clear()


def test_reserved_token_hold_blocks_concurrent_token_cap(db_session, monkeypatch):
    from app.ai.budgets import AIBudgetExceeded, reserve_ai_usage

    user = _mk_user(db_session, "token-hold@test.dev")
    monkeypatch.setenv("AI_FREE_TIER_DAILY_TOKEN_CAP", "4096")
    monkeypatch.setenv("AI_MAX_TOKENS_PER_REQUEST", "4096")
    get_settings.cache_clear()
    first = reserve_ai_usage(db_session, user_id=user.id, endpoint="/ai/ask", capability="tutoring")
    assert first.total_tokens == 4096
    try:
        reserve_ai_usage(db_session, user_id=user.id, endpoint="/ai/ask", capability="tutoring")
        raise AssertionError("second reservation should fail closed")
    except AIBudgetExceeded:
        pass
    get_settings.cache_clear()


def test_summary_parse_failure_keeps_spent_tokens(client, db_session, monkeypatch):
    user = _mk_user(db_session, "summary-parse@test.dev")
    headers = {"X-User-Id": str(user.id)}
    monkeypatch.setattr("app.api.routes.ai.is_llm_configured", lambda: True)

    def _generate(db, **kwargs):
        from app.ai.context import get_ai_context

        ctx = get_ai_context()
        if ctx is not None:
            ctx.last_llm = _Fake()
        raise ValueError("Invalid summary JSON shape")

    monkeypatch.setattr("app.api.routes.ai.generate_summary", _generate)
    course = client.post("/courses", json={"name": "Parse Course"}, headers=headers).json()
    resource = client.post(
        "/resources",
        json={"title": "Notes", "course_id": course["id"], "resource_type": "note"},
        headers=headers,
    ).json()
    res = client.post(
        "/ai/summaries",
        json={"resource_ids": [resource["id"]], "title": "Broken"},
        headers=headers,
    )
    assert res.status_code == 422
    usage = client.get("/ai/usage", headers=headers).json()
    assert usage["daily_tokens"] >= 5


def test_handwriting_empty_result_keeps_spent_tokens(client, db_session, monkeypatch):
    user = _mk_user(db_session, "handwriting-empty@test.dev")
    headers = {"X-User-Id": str(user.id)}
    monkeypatch.setattr("app.api.routes.ai.is_llm_configured", lambda: True)

    class _Empty:
        content = '{"text":""}'
        provider = "cursor"
        model_name = "auto"
        input_tokens = 3
        output_tokens = 2
        total_tokens = 5

    monkeypatch.setattr("app.api.routes.ai.recognize_handwriting", lambda **kwargs: _Empty())
    res = client.post(
        "/ai/handwriting",
        json={"image_base64": "aGVsbG8gd29ybGQ=", "mode": "text"},
        headers=headers,
    )
    assert res.status_code == 502
    usage = client.get("/ai/usage", headers=headers).json()
    assert usage["daily_tokens"] >= 5


def test_ask_ledger_failure_keeps_spent_tokens(client, db_session, monkeypatch):
    user = _mk_user(db_session, "ask-ledger@test.dev")
    headers = {"X-User-Id": str(user.id)}
    monkeypatch.setattr("app.api.routes.ai.is_llm_configured", lambda: True)
    monkeypatch.setattr("app.api.routes.ai.chat_completion", lambda **kwargs: _Fake())

    def _boom(*args, **kwargs):
        raise RuntimeError("ledger write failed")

    monkeypatch.setattr("app.api.routes.ai._record_ai_usage", _boom)
    with pytest.raises(RuntimeError, match="ledger write failed"):
        client.post(
            "/ai/ask",
            json={"message": "ledger fail", "allow_general_knowledge": True},
            headers=headers,
        )
    usage = client.get("/ai/usage", headers=headers).json()
    assert usage["daily_tokens"] == 5


def test_missing_provider_usage_keeps_token_hold(client, db_session, monkeypatch):
    user = _mk_user(db_session, "missing-usage@test.dev")
    headers = {"X-User-Id": str(user.id)}
    monkeypatch.setattr("app.api.routes.ai.is_llm_configured", lambda: True)

    class _NoUsage:
        content = "answer without usage"
        provider = "cursor"
        model_name = "auto"
        input_tokens = None
        output_tokens = None
        total_tokens = None

    monkeypatch.setattr("app.api.routes.ai.chat_completion", lambda **kwargs: _NoUsage())
    res = client.post(
        "/ai/ask",
        json={"message": "usage omitted", "allow_general_knowledge": True},
        headers=headers,
    )
    assert res.status_code == 200
    usage = client.get("/ai/usage", headers=headers).json()
    assert usage["daily_tokens"] == get_settings().ai_max_tokens_per_request


def test_adapter_error_keeps_provider_usage(client, db_session, monkeypatch):
    user = _mk_user(db_session, "adapter-usage@test.dev")
    headers = {"X-User-Id": str(user.id)}
    monkeypatch.setattr("app.api.routes.ai.is_llm_configured", lambda: True)

    def _boom(**kwargs):
        from app.ai.context import get_ai_context

        ctx = get_ai_context()
        if ctx is not None:
            ctx.last_llm = _Fake()
        raise RuntimeError("Cursor agent returned an empty answer")

    monkeypatch.setattr("app.api.routes.ai.chat_completion", _boom)
    res = client.post(
        "/ai/ask",
        json={"message": "empty", "allow_general_knowledge": True},
        headers=headers,
    )
    assert res.status_code == 200
    usage = client.get("/ai/usage", headers=headers).json()
    assert usage["daily_tokens"] == 5


def test_artifact_ledger_error_discards_artifact_and_closes_reservation(client, db_session, monkeypatch):
    user = _mk_user(db_session, "artifact-ledger@test.dev")
    headers = {"X-User-Id": str(user.id)}
    monkeypatch.setattr("app.api.routes.ai.is_llm_configured", lambda: True)

    def _generate(db, **kwargs):
        from app.ai.context import get_ai_context
        from app.models.study_artifact import StudyArtifact

        art = StudyArtifact(
            user_id=kwargs["user_id"],
            artifact_type="summary",
            title="Ledger fail",
            content_json={"sections": []},
        )
        db.add(art)
        db.commit()
        db.refresh(art)
        ctx = get_ai_context()
        if ctx is not None:
            ctx.last_llm = _Fake()
        return art

    def _boom(*args, **kwargs):
        raise RuntimeError("ledger write failed")

    monkeypatch.setattr("app.api.routes.ai.generate_summary", _generate)
    monkeypatch.setattr("app.api.routes.ai._record_ai_usage", _boom)
    course = client.post("/courses", json={"name": "Ledger Course"}, headers=headers).json()
    resource = client.post(
        "/resources",
        json={"title": "Notes", "course_id": course["id"], "resource_type": "note"},
        headers=headers,
    ).json()
    with pytest.raises(RuntimeError, match="ledger write failed"):
        client.post(
            "/ai/summaries",
            json={"resource_ids": [resource["id"]], "title": "Ledger fail"},
            headers=headers,
        )
    assert client.get("/ai/artifacts", headers=headers).json() == []
    from app.models.ai_usage_log import AIUsageLog

    rows = db_session.query(AIUsageLog).filter(AIUsageLog.user_id == user.id).all()
    assert rows
    assert all(row.status != "reserved" for row in rows)
    usage = client.get("/ai/usage", headers=headers).json()
    assert usage["daily_tokens"] == 5


def test_pre_provider_summary_failure_releases_token_hold(client, db_session, monkeypatch):
    user = _mk_user(db_session, "pre-provider-summary@test.dev")
    headers = {"X-User-Id": str(user.id)}
    monkeypatch.setattr("app.api.routes.ai.is_llm_configured", lambda: True)

    def _generate(db, **kwargs):
        raise ValueError("No indexed text found for this resource. Highlight text or reindex the PDF.")

    monkeypatch.setattr("app.api.routes.ai.generate_summary", _generate)
    course = client.post("/courses", json={"name": "Empty Course"}, headers=headers).json()
    resource = client.post(
        "/resources",
        json={"title": "Empty notes", "course_id": course["id"], "resource_type": "note"},
        headers=headers,
    ).json()
    res = client.post(
        "/ai/summaries",
        json={"resource_ids": [resource["id"]], "title": "No text"},
        headers=headers,
    )
    assert res.status_code == 422
    usage = client.get("/ai/usage", headers=headers).json()
    assert usage["daily_tokens"] == 0
    from app.models.ai_usage_log import AIUsageLog

    rows = db_session.query(AIUsageLog).filter(AIUsageLog.user_id == user.id).all()
    assert rows
    assert all(row.status != "reserved" for row in rows)
    assert all((row.total_tokens or 0) == 0 for row in rows)


def test_pre_provider_handwriting_failure_releases_token_hold(client, db_session, monkeypatch):
    user = _mk_user(db_session, "pre-provider-handwriting@test.dev")
    headers = {"X-User-Id": str(user.id)}
    monkeypatch.setattr("app.api.routes.ai.is_llm_configured", lambda: True)

    def _boom(**kwargs):
        raise RuntimeError("invalid handwriting image")

    monkeypatch.setattr("app.api.routes.ai.recognize_handwriting", _boom)
    res = client.post(
        "/ai/handwriting",
        json={"image_base64": "not-valid-image", "mode": "text"},
        headers=headers,
    )
    assert res.status_code == 502
    usage = client.get("/ai/usage", headers=headers).json()
    assert usage["daily_tokens"] == 0


def test_provider_failure_without_usage_keeps_token_hold(client, db_session, monkeypatch):
    user = _mk_user(db_session, "provider-no-usage@test.dev")
    headers = {"X-User-Id": str(user.id)}
    monkeypatch.setattr("app.api.routes.ai.is_llm_configured", lambda: True)

    def _boom(**kwargs):
        from app.ai.context import get_ai_context

        ctx = get_ai_context()
        if ctx is not None:
            ctx.provider_called = True
        raise RuntimeError("provider failed before usage")

    monkeypatch.setattr("app.api.routes.ai.chat_completion", _boom)
    res = client.post(
        "/ai/ask",
        json={"message": "provider fail", "allow_general_knowledge": True},
        headers=headers,
    )
    assert res.status_code == 200
    usage = client.get("/ai/usage", headers=headers).json()
    assert usage["daily_tokens"] == get_settings().ai_max_tokens_per_request
