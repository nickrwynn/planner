from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from app.scheduling.intent import parse_intent, suggest_intent


FIXTURE = Path(__file__).parent / "fixtures" / "calendar_intent" / "spec28.json"


def test_spec28_intent_fixtures():
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    now = datetime.fromisoformat(data["now"])
    for case in data["cases"]:
        parsed = parse_intent(case["text"], now=now, tz_name=data["timezone"])
        if "expect_tasks" in case:
            titles = [t["title"] for t in parsed.tasks]
            for title in case["expect_tasks"]:
                assert title in titles, (case["text"], titles)
        if "expect_events" in case:
            titles = [e["title"] for e in parsed.events]
            for title in case["expect_events"]:
                assert title in titles
        if "expect_constraint" in case:
            types = [c["type"] for c in parsed.constraints]
            assert case["expect_constraint"] in types, (case["text"], types)
        if "expect_preference" in case:
            types = [p["type"] for p in parsed.preferences]
            assert case["expect_preference"] in types
        if "expect_scope" in case:
            assert parsed.scope == case["expect_scope"]
        suggestion = suggest_intent(case["text"], now=now, tz_name=data["timezone"])
        assert suggestion["may_commit"] is False
        assert suggestion["may_relax_hard_constraints"] is False
        assert suggestion["suggestion_only"] is True


def test_ambiguous_friday_asks_clarification():
    parsed = parse_intent("Can we do something Friday?", now=datetime.fromisoformat("2026-04-06T15:00:00+00:00"))
    assert parsed.clarification_needed is True
    assert parsed.clarification_questions


def test_empty_intent_asks_clarification():
    parsed = parse_intent("  ")
    assert parsed.clarification_needed is True


def test_intent_endpoint_does_not_commit(client):
    res = client.post("/calendar/intent", json={"text": "I need eight hours of sleep."})
    assert res.status_code == 200
    body = res.json()
    assert body["may_commit"] is False
    blocks = client.get("/calendar/blocks").json()
    assert blocks == []
