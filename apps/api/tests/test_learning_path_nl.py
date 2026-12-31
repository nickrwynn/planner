from __future__ import annotations

FPGA = (
    "I want to learn FPGA development. I already know C++ and computer architecture, "
    "but I have limited digital logic experience. I can dedicate six hours per week."
)
# The spec example uses words, so also cover a numeric hours form.
FPGA_NUMERIC = (
    "I want to learn FPGA development. I already know C++ and computer architecture, "
    "but I have limited digital logic experience. I can dedicate 6 hours per week."
)


def test_nl_draft_parses_fpga_example_without_saving(client):
    before = client.get("/learning-paths").json()
    res = client.post("/learning-paths/draft-from-nl", json={"message": FPGA_NUMERIC})
    assert res.status_code == 200
    draft = res.json()
    assert "FPGA" in draft["title"] or "Fpga" in draft["title"] or "fpga" in draft["title"].lower()
    assert draft["saved"] is False
    assert draft["weekly_minutes_budget"] == 360
    assert draft["prior_knowledge"]
    assert any("digital logic" in p.lower() for p in draft["prerequisites"])
    assert any("not enroll" in a.lower() or "purchase" in a.lower() for a in draft["assumptions"])
    after = client.get("/learning-paths").json()
    assert len(after) == len(before)


def test_nl_draft_caps_weekly_budget_at_one_week(client):
    draft = client.post(
        "/learning-paths/draft-from-nl",
        json={"message": "I want to learn FPGA development. I can dedicate 200 hours per week."},
    ).json()
    assert draft["weekly_minutes_budget"] == 10080
    saved = client.post(
        "/learning-paths",
        json={
            "title": draft["title"],
            "description": draft["description"],
            "kind": draft["kind"],
            "objectives": draft["objectives"],
            "weekly_minutes_budget": draft["weekly_minutes_budget"],
        },
    )
    assert saved.status_code == 200
    assert saved.json()["weekly_minutes_budget"] == 10080


def test_nl_save_after_edit_creates_path_without_course(client):
    draft = client.post("/learning-paths/draft-from-nl", json={"message": FPGA_NUMERIC}).json()
    courses_before = client.get("/courses").json()
    saved = client.post(
        "/learning-paths",
        json={
            "title": draft["title"],
            "description": draft["description"],
            "kind": draft["kind"],
            "objectives": draft["objectives"],
            "prior_knowledge": draft["prior_knowledge"],
            "prerequisites": draft["prerequisites"],
            "curriculum": draft["curriculum"],
            "weekly_minutes_budget": draft["weekly_minutes_budget"],
        },
    )
    assert saved.status_code == 200
    body = saved.json()
    assert body["legacy_course_id"] is None
    assert body["weekly_minutes_budget"] == 360
    assert len(client.get("/courses").json()) == len(courses_before)


def test_nl_parser_accepts_spec_wording_hours_phrase(client):
    # Keep the frozen spec sentence as a fixture even if hours are spelled out.
    res = client.post("/learning-paths/draft-from-nl", json={"message": FPGA})
    assert res.status_code == 200
    body = res.json()
    assert body["saved"] is False
    assert body["weekly_minutes_budget"] == 360


def test_nl_parser_keeps_abbreviations_and_safe_kinds(client):
    node = client.post("/learning-paths/draft-from-nl", json={"message": "I want to learn Node.js"}).json()
    assert node["title"] == "Node.js"
    history = client.post("/learning-paths/draft-from-nl", json={"message": "I want to learn U.S. history"}).json()
    assert "U.S. history" in history["title"]
    skills = client.post("/learning-paths/draft-from-nl", json={"message": "I want to learn study skills"}).json()
    assert skills["kind"] == "general"
    example = client.post("/learning-paths/draft-from-nl", json={"message": "I want to learn example problems"}).json()
    assert example["kind"] != "certification"
    exam = client.post("/learning-paths/draft-from-nl", json={"message": "I want to prepare for the exam"}).json()
    assert exam["kind"] == "certification"
    chemistry = client.post(
        "/learning-paths/draft-from-nl",
        json={"message": "I want to learn physical chemistry"},
    ).json()
    assert chemistry["kind"] != "physical"
    prior = client.post(
        "/learning-paths/draft-from-nl",
        json={"message": "I want to learn APIs. I already know Node.js and U.S. history."},
    ).json()
    assert "Node.js" in (prior["prior_knowledge"] or "")
    assert "U.S. history" in (prior["prior_knowledge"] or "")
    titled = client.post(
        "/learning-paths/draft-from-nl",
        json={"message": "I want to learn U.S. History. I can dedicate 6 hours per week."},
    ).json()
    assert titled["title"] == "U.S. History"
    safety = client.post(
        "/learning-paths/draft-from-nl",
        json={"message": "I want to learn A.I. Safety."},
    ).json()
    assert safety["title"] == "A.I. Safety"
    known = client.post(
        "/learning-paths/draft-from-nl",
        json={"message": "I want to learn APIs. I already know U.S. History and C++."},
    ).json()
    assert "U.S. History" in (known["prior_knowledge"] or "")


def test_nl_enrichment_falls_back_on_non_object_json(client, monkeypatch):
    class _Fake:
        content = '["not", "an", "object"]'
        provider = "cursor"
        model_name = "auto"
        input_tokens = 2
        output_tokens = 2
        total_tokens = 4

    def _complete(**kwargs):
        from app.ai.context import get_ai_context

        fake = _Fake()
        ctx = get_ai_context()
        if ctx is not None:
            ctx.last_llm = fake
        return fake

    monkeypatch.setattr("app.api.routes.learning_paths.is_llm_configured", lambda: True)
    monkeypatch.setattr("app.services.learning_path_nl.is_llm_configured", lambda: True)
    monkeypatch.setattr("app.services.learning_path_nl.chat_completion", _complete)
    res = client.post("/learning-paths/draft-from-nl", json={"message": FPGA_NUMERIC})
    assert res.status_code == 200
    body = res.json()
    assert body["saved"] is False
    assert body["provider"] == "deterministic"
    assert any("enrichment failed" in a.lower() for a in body["assumptions"])


def test_nl_enrichment_copies_effort_and_finalizes_usage(client, db_session, monkeypatch):
    class _Fake:
        content = (
            '{"title":"FPGA development","kind":"general","estimated_effort_hours":42,'
            '"weekly_minutes_budget":300,"objectives":["Build a blinky"]}'
        )
        provider = "cursor"
        model_name = "auto"
        input_tokens = 8
        output_tokens = 6
        total_tokens = 14

    def _complete(**kwargs):
        from app.ai.context import get_ai_context

        fake = _Fake()
        ctx = get_ai_context()
        if ctx is not None:
            ctx.last_llm = fake
        return fake

    monkeypatch.setattr("app.api.routes.learning_paths.is_llm_configured", lambda: True)
    monkeypatch.setattr("app.services.learning_path_nl.is_llm_configured", lambda: True)
    monkeypatch.setattr("app.services.learning_path_nl.chat_completion", _complete)
    res = client.post("/learning-paths/draft-from-nl", json={"message": FPGA_NUMERIC})
    assert res.status_code == 200
    body = res.json()
    assert body["estimated_effort_hours"] == 42
    assert body["weekly_minutes_budget"] == 300
    from app.models.ai_usage_log import AIUsageLog

    rows = db_session.query(AIUsageLog).filter(AIUsageLog.endpoint == "/learning-paths/draft-from-nl").all()
    assert rows
    assert all(row.status != "reserved" for row in rows)
    assert any(row.total_tokens == 14 for row in rows)


def test_nl_enrichment_rejects_nonfinite_and_out_of_range_numbers(client, monkeypatch):
    class _Fake:
        content = (
            '{"title":"FPGA development","kind":"NOT_A_KIND","estimated_effort_hours":"inf",'
            '"weekly_minutes_budget":20000}'
        )
        provider = "cursor"
        model_name = "auto"
        input_tokens = 4
        output_tokens = 4
        total_tokens = 8

    def _complete(**kwargs):
        from app.ai.context import get_ai_context

        fake = _Fake()
        ctx = get_ai_context()
        if ctx is not None:
            ctx.last_llm = fake
        return fake

    monkeypatch.setattr("app.api.routes.learning_paths.is_llm_configured", lambda: True)
    monkeypatch.setattr("app.services.learning_path_nl.is_llm_configured", lambda: True)
    monkeypatch.setattr("app.services.learning_path_nl.chat_completion", _complete)
    res = client.post("/learning-paths/draft-from-nl", json={"message": FPGA_NUMERIC})
    assert res.status_code == 200
    body = res.json()
    assert body["kind"] == "general"
    assert body["weekly_minutes_budget"] == 360
    assert body["estimated_effort_hours"] == 48


def test_nl_draft_falls_back_when_ai_cap_is_reached(client, db_session, monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setenv("AI_FREE_TIER_DAILY_REQUEST_CAP", "0")
    get_settings.cache_clear()
    monkeypatch.setattr("app.api.routes.learning_paths.is_llm_configured", lambda: True)
    res = client.post("/learning-paths/draft-from-nl", json={"message": FPGA_NUMERIC})
    assert res.status_code == 200
    body = res.json()
    assert body["saved"] is False
    assert body["provider"] == "deterministic"
    assert any("deterministic draft" in a.lower() for a in body["assumptions"])
    get_settings.cache_clear()


def test_nl_parser_rejects_negated_familiarity_and_keeps_spec_fields(client):
    negated = client.post(
        "/learning-paths/draft-from-nl",
        json={"message": "I want to learn FPGA development. I am not familiar with Verilog."},
    ).json()
    assert not negated["prior_knowledge"]
    unfamiliar = client.post(
        "/learning-paths/draft-from-nl",
        json={"message": "I want to learn FPGA development. I am unfamiliar with Verilog."},
    ).json()
    assert not unfamiliar["prior_knowledge"]
    hedged = client.post(
        "/learning-paths/draft-from-nl",
        json={"message": "I want to learn FPGA development. I am not really familiar with Verilog."},
    ).json()
    assert not hedged["prior_knowledge"]
    unsure = client.post(
        "/learning-paths/draft-from-nl",
        json={"message": "I want to learn FPGA development. I am not sure I know Verilog."},
    ).json()
    assert not unsure["prior_knowledge"]
    longer_hedge = client.post(
        "/learning-paths/draft-from-nl",
        json={"message": "I want to learn FPGA development. I am not sure whether I am familiar with Verilog."},
    ).json()
    assert not longer_hedge["prior_knowledge"]
    nothing = client.post(
        "/learning-paths/draft-from-nl",
        json={"message": "I want to learn FPGA development. I know nothing about Verilog."},
    ).json()
    assert not nothing["prior_knowledge"]
    single_letter = client.post(
        "/learning-paths/draft-from-nl",
        json={"message": "I want to learn C. I can dedicate 6 hours per week."},
    ).json()
    assert single_letter["title"] == "C"
    lowercase_next = client.post(
        "/learning-paths/draft-from-nl",
        json={"message": "I want to learn piano. i can dedicate 6 hours per week."},
    ).json()
    assert lowercase_next["title"] == "Piano"
    spec = client.post("/learning-paths/draft-from-nl", json={"message": FPGA_NUMERIC}).json()
    assert spec["prior_knowledge"] == "C++ and computer architecture"
    multiline = client.post(
        "/learning-paths/draft-from-nl",
        json={"message": "I want to learn FPGA development\nI can dedicate 6 hours per week."},
    ).json()
    assert multiline["title"] == "FPGA development"
    crossed = client.post(
        "/learning-paths/draft-from-nl",
        json={"message": "I have limited time. Later I gained digital logic experience."},
    ).json()
    assert crossed["prerequisites"] == []


def test_nl_enrichment_ignores_infinite_weekly_budget(client, monkeypatch):
    class _Fake:
        content = '{"title":"FPGA development","weekly_minutes_budget":"inf","estimated_effort_hours":12}'
        provider = "cursor"
        model_name = "auto"
        input_tokens = 2
        output_tokens = 2
        total_tokens = 4

    def _complete(**kwargs):
        from app.ai.context import get_ai_context

        fake = _Fake()
        ctx = get_ai_context()
        if ctx is not None:
            ctx.last_llm = fake
        return fake

    monkeypatch.setattr("app.api.routes.learning_paths.is_llm_configured", lambda: True)
    monkeypatch.setattr("app.services.learning_path_nl.is_llm_configured", lambda: True)
    monkeypatch.setattr("app.services.learning_path_nl.chat_completion", _complete)
    res = client.post("/learning-paths/draft-from-nl", json={"message": FPGA_NUMERIC})
    assert res.status_code == 200
    body = res.json()
    assert body["weekly_minutes_budget"] == 360
    assert body["estimated_effort_hours"] == 12
    assert body["provider"] == "cursor"
