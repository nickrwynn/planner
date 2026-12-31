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


def test_learning_approval_keeps_excluded_note_sessions(client):
    note = client.post(
        "/tasks",
        json={"title": "Scratch note", "estimated_minutes": 30, "logistics_json": {"kind": "note"}},
    ).json()
    kept = client.post(
        "/calendar/blocks",
        json={
            "kind": "work_session",
            "title": "Note session",
            "task_id": note["id"],
            "start_at": "2026-04-06T15:00:00+00:00",
            "end_at": "2026-04-06T15:30:00+00:00",
        },
    ).json()
    client.post("/tasks", json={"title": "Lab writeup", "estimated_minutes": 60, "task_type": "assignment"})
    start, end = _horizon()
    body = client.post(
        "/calendar/from-learning",
        json={"horizon_start": start.isoformat(), "horizon_end": end.isoformat(), "scope": "week"},
    ).json()
    pid = body["alternatives"][0]["id"]
    assert client.post(f"/calendar/proposals/{pid}/approve").status_code == 200
    blocks = {b["id"]: b for b in client.get("/calendar/blocks").json()}
    assert kept["id"] in blocks
    assert blocks[kept["id"]]["title"] == "Note session"


def test_completed_studyflow_session_does_not_block_later_stage(client, db_session):
    from uuid import UUID
    from app.models.calendar import CalendarBlock

    course = client.post("/courses", json={"name": "Biology"}).json()
    client.get(f"/study-flows/by-course/{course['id']}")
    start, end = _horizon()
    first = client.post(
        "/calendar/from-learning",
        json={"horizon_start": start.isoformat(), "horizon_end": end.isoformat(), "scope": "week"},
    ).json()
    assert client.post(f"/calendar/proposals/{first['alternatives'][0]['id']}/approve").status_code == 200
    block = next(b for b in client.get("/calendar/blocks").json() if str(b["title"]).startswith("StudyFlow"))
    row = db_session.get(CalendarBlock, UUID(block["id"]))
    row.completed = True
    db_session.add(row)
    db_session.commit()
    second = client.post(
        "/calendar/from-learning",
        json={"horizon_start": start.isoformat(), "horizon_end": end.isoformat(), "scope": "week"},
    ).json()
    titles = [s["title"] for alt in second["alternatives"] for s in alt["sessions"] if str(s["title"]).startswith("StudyFlow")]
    assert titles


def test_finished_run_marks_learning_draft_stale(client, db_session):
    from uuid import UUID
    from app.models.study_flow import StudyFlowRun

    course = client.post("/courses", json={"name": "Chemistry"}).json()
    flow = client.get(f"/study-flows/by-course/{course['id']}").json()
    start, end = _horizon()
    draft = client.post(
        "/calendar/from-learning",
        json={"horizon_start": start.isoformat(), "horizon_end": end.isoformat(), "scope": "week"},
    ).json()
    run = db_session.get(StudyFlowRun, UUID(flow["active_run"]["id"]))
    run.status = "completed"
    db_session.add(run)
    db_session.commit()
    approved = client.post(f"/calendar/proposals/{draft['alternatives'][0]['id']}/approve")
    assert approved.status_code == 409
    assert approved.json()["detail"] == "STALE_PROPOSAL"


def test_approved_studyflow_session_is_not_scheduled_twice(client):
    course = client.post("/courses", json={"name": "Biology"}).json()
    client.get(f"/study-flows/by-course/{course['id']}")
    start, end = _horizon()
    first = client.post(
        "/calendar/from-learning",
        json={"horizon_start": start.isoformat(), "horizon_end": end.isoformat(), "scope": "week"},
    ).json()
    pid = first["alternatives"][0]["id"]
    assert client.post(f"/calendar/proposals/{pid}/approve").status_code == 200
    before = [b for b in client.get("/calendar/blocks").json() if str(b["title"]).startswith("StudyFlow")]
    assert before
    locked = client.patch(f"/calendar/blocks/{before[0]['id']}", json={"locked": True})
    assert locked.status_code == 200
    second = client.post(
        "/calendar/from-learning",
        json={"horizon_start": start.isoformat(), "horizon_end": end.isoformat(), "scope": "week"},
    ).json()
    sessions = [s for alt in second["alternatives"] for s in alt["sessions"] if str(s["title"]).startswith("StudyFlow")]
    assert len(sessions) == 1
