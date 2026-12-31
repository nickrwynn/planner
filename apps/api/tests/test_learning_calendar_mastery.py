from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.learning.duration import estimate_duration


def test_duration_estimate_uses_actuals_and_buffer():
    report = estimate_duration(
        [
            {"estimated_minutes": 60, "actual_minutes": 90},
            {"estimated_minutes": 60, "actual_minutes": 80},
        ]
    )
    assert report["estimated_minutes"] == 85
    assert report["buffer_minutes"] >= 10
    assert report["productivity_inferred_from_time"] is False


def test_mastery_aware_demand_adds_review(client):
    concept = client.post("/learning/graph/nodes", json={"node_type": "concept", "title": "Limits"}).json()
    client.post(
        "/learning/events",
        json={"concept_id": concept["id"], "event_type": "assessment_failed", "outcome": "failed"},
    )
    demand = client.get("/learning/demand?mastery_aware=true").json()
    assert demand["mastery_aware"] is True
    assert any(item["kind"] == "review" for item in demand["items"])
    start = datetime(2026, 4, 6, 12, 0, tzinfo=timezone.utc)
    res = client.post(
        "/calendar/from-learning/mastery",
        json={
            "horizon_start": start.isoformat(),
            "horizon_end": (start + timedelta(days=2)).isoformat(),
            "scope": "week",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["calendar_writes_mastery"] is False
    assert body["user_must_approve_calendar_changes"] is True
    assert any(item["kind"] == "review" for item in body["demand"]["items"])
    assert body["count"] >= 1
    session_titles = {session["title"] for alt in body["alternatives"] for session in alt["sessions"]}
    assert "Review session" in session_titles
    blocks = client.get("/calendar/blocks").json()
    assert not any(b["kind"] == "work_session" for b in blocks)


def test_mastery_from_learning_intent_text_does_not_mutate(client):
    before_tasks = client.get("/tasks").json()
    before_blocks = client.get("/calendar/blocks").json()
    start = datetime(2026, 4, 6, 12, 0, tzinfo=timezone.utc)
    res = client.post(
        "/calendar/from-learning/mastery",
        json={
            "horizon_start": start.isoformat(),
            "horizon_end": (start + timedelta(days=2)).isoformat(),
            "scope": "week",
            "text": "Keep Saturday afternoon free. Study programming six hours per week.",
        },
    )
    assert res.status_code == 200
    assert client.get("/tasks").json() == before_tasks
    assert client.get("/calendar/blocks").json() == before_blocks
