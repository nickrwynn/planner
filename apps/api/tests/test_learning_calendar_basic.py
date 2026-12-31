from __future__ import annotations

from datetime import datetime, timedelta, timezone


def _horizon():
    start = datetime(2026, 4, 6, 12, 0, tzinfo=timezone.utc)
    return start, start + timedelta(days=2)


def test_from_learning_creates_drafts_only(client):
    client.post("/tasks", json={"title": "Lab writeup", "estimated_minutes": 60, "task_type": "assignment"})
    start, end = _horizon()
    res = client.post(
        "/calendar/from-learning",
        json={"horizon_start": start.isoformat(), "horizon_end": end.isoformat(), "scope": "week"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["calendar_writes_mastery"] is False
    assert body["user_must_approve_calendar_changes"] is True
    assert body["count"] >= 1
    blocks = client.get("/calendar/blocks").json()
    assert not any(b["kind"] == "work_session" for b in blocks)
    pid = body["alternatives"][0]["id"]
    assert client.post(f"/calendar/proposals/{pid}/reject").status_code == 200
    blocks = client.get("/calendar/blocks").json()
    assert not any(b["kind"] == "work_session" for b in blocks)


def test_from_learning_schedules_studyflow_demand(client):
    course = client.post("/courses", json={"name": "Biology"}).json()
    client.get(f"/study-flows/by-course/{course['id']}")
    start, end = _horizon()
    res = client.post(
        "/calendar/from-learning",
        json={"horizon_start": start.isoformat(), "horizon_end": end.isoformat(), "scope": "week"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["count"] >= 1
    demand_titles = {item["title"] for item in body["demand"]["items"]}
    assert any(title.startswith("StudyFlow") for title in demand_titles)
    session_titles = {session["title"] for alt in body["alternatives"] for session in alt["sessions"]}
    assert any(title.startswith("StudyFlow") for title in session_titles)
    blocks = client.get("/calendar/blocks").json()
    assert not any(b["kind"] == "work_session" for b in blocks)
    pid = body["alternatives"][0]["id"]
    approved = client.post(f"/calendar/proposals/{pid}/approve")
    assert approved.status_code == 200
    blocks = client.get("/calendar/blocks").json()
    assert any(b["kind"] == "work_session" and str(b["title"]).startswith("StudyFlow") for b in blocks)


def test_from_learning_intent_text_does_not_mutate_before_approval(client):
    client.post("/tasks", json={"title": "Lab writeup", "estimated_minutes": 60, "task_type": "assignment"})
    before_tasks = client.get("/tasks").json()
    before_blocks = client.get("/calendar/blocks").json()
    before_state = client.get("/calendar/state").json()
    start, end = _horizon()
    res = client.post(
        "/calendar/from-learning",
        json={
            "horizon_start": start.isoformat(),
            "horizon_end": end.isoformat(),
            "scope": "week",
            "text": "Keep Saturday afternoon free. I need eight hours of sleep. Study programming six hours per week.",
        },
    )
    assert res.status_code == 200
    assert client.get("/tasks").json() == before_tasks
    assert client.get("/calendar/blocks").json() == before_blocks
    after_state = client.get("/calendar/state").json()
    assert after_state["min_sleep_minutes"] == before_state["min_sleep_minutes"]
    assert after_state["calendar_version"] == before_state["calendar_version"]


def test_from_learning_approve_creates_sessions_only_after_approval(client):
    client.post("/tasks", json={"title": "Lab writeup", "estimated_minutes": 60, "task_type": "assignment"})
    start, end = _horizon()
    body = client.post(
        "/calendar/from-learning",
        json={"horizon_start": start.isoformat(), "horizon_end": end.isoformat(), "scope": "week"},
    ).json()
    pid = body["alternatives"][0]["id"]
    assert not any(b["kind"] == "work_session" for b in client.get("/calendar/blocks").json())
    approved = client.post(f"/calendar/proposals/{pid}/approve")
    assert approved.status_code == 200
    blocks = client.get("/calendar/blocks").json()
    assert any(b["kind"] == "work_session" for b in blocks)
