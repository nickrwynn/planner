from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID

from app.models.user import User


UTC = timezone.utc


def _iso(dt: datetime) -> str:
    return dt.isoformat()


def test_calendar_domain_session_does_not_change_deadline(client):
    due = datetime(2026, 4, 8, 17, 0, tzinfo=UTC)
    task = client.post(
        "/tasks",
        json={"title": "Essay", "estimated_minutes": 120, "due_at": _iso(due), "task_type": "assignment"},
    ).json()
    start = datetime(2026, 4, 6, 14, 0, tzinfo=UTC)
    s1 = client.post(
        "/calendar/blocks",
        json={
            "task_id": task["id"],
            "kind": "work_session",
            "title": "Essay session 1",
            "start_at": _iso(start),
            "end_at": _iso(start + timedelta(hours=1)),
        },
    )
    assert s1.status_code == 200
    moved = client.patch(
        f"/calendar/blocks/{s1.json()['id']}",
        json={"start_at": _iso(start + timedelta(hours=2)), "end_at": _iso(start + timedelta(hours=3))},
    )
    assert moved.status_code == 200
    refreshed = client.get(f"/tasks/{task['id']}").json()
    assert refreshed["due_at"].startswith("2026-04-08T17:00:00")


def test_solve_approve_stale_and_undo(client):
    horizon_start = datetime(2026, 4, 6, 12, 0, tzinfo=UTC)
    horizon_end = datetime(2026, 4, 7, 12, 0, tzinfo=UTC)
    client.post("/tasks", json={"title": "Problem set", "estimated_minutes": 60, "task_type": "assignment"})
    state = client.get("/calendar/state").json()
    solved = client.post(
        "/calendar/solve",
        json={
            "horizon_start": _iso(horizon_start),
            "horizon_end": _iso(horizon_end),
            "profile": "balanced",
            "scope": "everything",
            "expected_version": state["calendar_version"],
        },
    )
    assert solved.status_code == 200
    body = solved.json()
    assert body["status"] == "draft"
    assert body["solver_status"] in {"OPTIMAL", "FEASIBLE"}
    assert body["validation"]["ok"] is True

    # Concurrent edit bumps version and makes the proposal stale.
    client.post(
        "/calendar/blocks",
        json={
            "kind": "event",
            "title": "Standup",
            "start_at": _iso(horizon_start + timedelta(hours=1)),
            "end_at": _iso(horizon_start + timedelta(hours=2)),
            "locked": True,
        },
    )
    stale = client.post(f"/calendar/proposals/{body['id']}/approve", json={})
    assert stale.status_code == 409
    assert stale.json()["detail"] == "STALE_PROPOSAL"

    state = client.get("/calendar/state").json()
    solved2 = client.post(
        "/calendar/solve",
        json={
            "horizon_start": _iso(horizon_start),
            "horizon_end": _iso(horizon_end),
            "expected_version": state["calendar_version"],
        },
    ).json()
    approved = client.post(
        f"/calendar/proposals/{solved2['id']}/approve",
        json={"expected_version": solved2["calendar_version"]},
    )
    assert approved.status_code == 200
    blocks = client.get("/calendar/blocks").json()
    assert any(b["kind"] == "work_session" for b in blocks)

    before_undo = client.get("/calendar/blocks").json()
    assert any(b["kind"] == "work_session" for b in before_undo)
    undone = client.post("/calendar/undo")
    assert undone.status_code == 200
    after_undo = client.get("/calendar/blocks").json()
    assert not any(b["kind"] == "work_session" for b in after_undo)


def test_reject_proposal(client):
    horizon_start = datetime(2026, 4, 6, 12, 0, tzinfo=UTC)
    horizon_end = datetime(2026, 4, 7, 12, 0, tzinfo=UTC)
    client.post("/tasks", json={"title": "Quiz review", "estimated_minutes": 30})
    solved = client.post(
        "/calendar/solve",
        json={"horizon_start": _iso(horizon_start), "horizon_end": _iso(horizon_end)},
    ).json()
    rejected = client.post(f"/calendar/proposals/{solved['id']}/reject")
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rejected"
    blocks = client.get("/calendar/blocks").json()
    assert not any(b["kind"] == "work_session" for b in blocks)


def test_feasibility_endpoint(client):
    horizon_start = datetime(2026, 4, 6, 12, 0, tzinfo=UTC)
    horizon_end = datetime(2026, 4, 7, 12, 0, tzinfo=UTC)
    client.post("/tasks", json={"title": "Huge", "estimated_minutes": 20 * 60})
    res = client.post(
        "/calendar/feasibility",
        json={"horizon_start": _iso(horizon_start), "horizon_end": _iso(horizon_end)},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["shortfall_minutes"] > 0
    assert body["feasible_load"] is False


def test_calendar_ownership(client, db_session):
    u1 = User(email="cal1@test.dev", name="cal1")
    u2 = User(email="cal2@test.dev", name="cal2")
    db_session.add_all([u1, u2])
    db_session.commit()
    db_session.refresh(u1)
    db_session.refresh(u2)
    h1 = {"X-User-Id": str(u1.id)}
    h2 = {"X-User-Id": str(u2.id)}
    horizon_start = datetime(2026, 4, 6, 12, 0, tzinfo=UTC)
    horizon_end = datetime(2026, 4, 7, 12, 0, tzinfo=UTC)
    client.post("/tasks", json={"title": "Private", "estimated_minutes": 30}, headers=h1)
    solved = client.post(
        "/calendar/solve",
        json={"horizon_start": _iso(horizon_start), "horizon_end": _iso(horizon_end)},
        headers=h1,
    )
    assert solved.status_code == 200
    pid = solved.json()["id"]
    assert client.get(f"/calendar/proposals/{pid}", headers=h2).status_code == 404
    block = client.post(
        "/calendar/blocks",
        json={
            "kind": "event",
            "title": "Secret",
            "start_at": _iso(horizon_start),
            "end_at": _iso(horizon_start + timedelta(hours=1)),
        },
        headers=h1,
    ).json()
    assert client.patch(f"/calendar/blocks/{block['id']}", json={"locked": True}, headers=h2).status_code == 404
    UUID(pid)


def test_state_undo_restores_previous_settings(client):
    before = client.get("/calendar/state").json()
    patched = client.patch("/calendar/state", json={"timezone": "America/Chicago", "min_sleep_minutes": 420})
    assert patched.status_code == 200
    undone = client.post("/calendar/undo")
    assert undone.status_code == 200
    after = client.get("/calendar/state").json()
    assert after["timezone"] == before["timezone"]
    assert after["min_sleep_minutes"] == before["min_sleep_minutes"]


def test_second_undo_steps_further_back(client):
    first = client.post(
        "/calendar/blocks",
        json={
            "kind": "event",
            "title": "First",
            "start_at": "2026-04-06T13:00:00+00:00",
            "end_at": "2026-04-06T14:00:00+00:00",
        },
    )
    assert first.status_code == 200
    second = client.post(
        "/calendar/blocks",
        json={
            "kind": "event",
            "title": "Second",
            "start_at": "2026-04-06T15:00:00+00:00",
            "end_at": "2026-04-06T16:00:00+00:00",
        },
    )
    assert second.status_code == 200
    assert client.post("/calendar/undo").status_code == 200
    titles = {b["title"] for b in client.get("/calendar/blocks").json()}
    assert "First" in titles
    assert "Second" not in titles
    assert client.post("/calendar/undo").status_code == 200
    titles = {b["title"] for b in client.get("/calendar/blocks").json()}
    assert "First" not in titles
    assert "Second" not in titles


def test_invalid_block_update_does_not_consume_undo(client):
    created = client.post(
        "/calendar/blocks",
        json={
            "kind": "event",
            "title": "Keep",
            "start_at": "2026-04-06T13:00:00+00:00",
            "end_at": "2026-04-06T14:00:00+00:00",
        },
    ).json()
    bad = client.patch(
        f"/calendar/blocks/{created['id']}",
        json={"end_at": "2026-04-06T12:00:00+00:00"},
    )
    assert bad.status_code == 400
    assert client.post("/calendar/undo").status_code == 200
    assert client.get("/calendar/blocks").json() == []


def test_approve_allows_preserved_session_of_done_task(client):
    task = client.post("/tasks", json={"title": "Done work", "estimated_minutes": 60}).json()
    client.post(
        "/calendar/blocks",
        json={
            "kind": "work_session",
            "title": "Done work",
            "task_id": task["id"],
            "start_at": "2026-04-06T13:00:00+00:00",
            "end_at": "2026-04-06T14:00:00+00:00",
            "completed": True,
        },
    )
    client.patch(f"/tasks/{task['id']}", json={"status": "done"})
    client.post("/tasks", json={"title": "Next", "estimated_minutes": 60})
    solved = client.post(
        "/calendar/solve",
        json={"horizon_start": "2026-04-06T12:00:00+00:00", "horizon_end": "2026-04-07T12:00:00+00:00"},
    ).json()
    approved = client.post(f"/calendar/proposals/{solved['id']}/approve", json={})
    assert approved.status_code == 200


def test_find_a_spot_approval_keeps_preserved_session_fields(client):
    kept_task = client.post("/tasks", json={"title": "Kept", "estimated_minutes": 60}).json()
    kept = client.post(
        "/calendar/blocks",
        json={
            "kind": "work_session",
            "title": "Kept session",
            "task_id": kept_task["id"],
            "start_at": "2026-04-06T14:00:00+00:00",
            "end_at": "2026-04-06T15:00:00+00:00",
            "recurrence_rule": "FREQ=WEEKLY;COUNT=4",
            "travel_minutes": 10,
            "setup_minutes": 5,
            "source": "native",
        },
    ).json()
    inserted = client.post("/tasks", json={"title": "Inserted", "estimated_minutes": 60}).json()
    solved = client.post(
        "/calendar/solve",
        json={
            "horizon_start": "2026-04-06T12:00:00+00:00",
            "horizon_end": "2026-04-08T12:00:00+00:00",
            "scope": "find_a_spot",
            "insert_task_ids": [inserted["id"]],
        },
    ).json()
    assert solved["solver_status"] in {"OPTIMAL", "FEASIBLE"}
    approved = client.post(f"/calendar/proposals/{solved['id']}/approve", json={})
    assert approved.status_code == 200
    blocks = {b["id"]: b for b in client.get("/calendar/blocks").json()}
    preserved = blocks[kept["id"]]
    assert preserved["recurrence_rule"] == "FREQ=WEEKLY;COUNT=4"
    assert preserved["travel_minutes"] == 10
    assert preserved["setup_minutes"] == 5
    assert preserved["start_at"].startswith("2026-04-06T14:00:00")


def test_approval_keeps_unassigned_work_session(client):
    loose = client.post(
        "/calendar/blocks",
        json={
            "kind": "work_session",
            "title": "Unassigned review",
            "start_at": "2026-04-06T16:00:00+00:00",
            "end_at": "2026-04-06T17:00:00+00:00",
        },
    ).json()
    client.post("/tasks", json={"title": "Essay", "estimated_minutes": 60})
    solved = client.post(
        "/calendar/solve",
        json={"horizon_start": "2026-04-06T12:00:00+00:00", "horizon_end": "2026-04-07T12:00:00+00:00"},
    ).json()
    assert solved["solver_status"] in {"OPTIMAL", "FEASIBLE"}
    assert client.post(f"/calendar/proposals/{solved['id']}/approve", json={}).status_code == 200
    blocks = client.get("/calendar/blocks").json()
    match = next(b for b in blocks if b["id"] == loose["id"])
    assert match["title"] == "Unassigned review"
    assert match["start_at"].startswith("2026-04-06T16:00:00")


def test_locked_weekly_session_does_not_erase_remaining_effort(client):
    task = client.post("/tasks", json={"title": "Reading", "estimated_minutes": 120}).json()
    client.post(
        "/calendar/blocks",
        json={
            "kind": "work_session",
            "title": "Weekly reading",
            "task_id": task["id"],
            "start_at": "2026-04-06T14:00:00+00:00",
            "end_at": "2026-04-06T14:30:00+00:00",
            "locked": True,
            "recurrence_rule": "FREQ=WEEKLY",
        },
    )
    solved = client.post(
        "/calendar/solve",
        json={"horizon_start": "2026-04-06T12:00:00+00:00", "horizon_end": "2026-04-07T12:00:00+00:00"},
    ).json()
    assert solved["solver_status"] in {"OPTIMAL", "FEASIBLE"}
    sessions = [s for s in solved["payload"]["sessions"] if s.get("task_id") == task["id"] and not s.get("locked")]
    assert sessions, solved["payload"]


def test_overlapping_unlocked_session_keeps_scheduled_minutes(client):
    horizon_start = datetime(2026, 4, 6, 12, 0, tzinfo=UTC)
    horizon_end = datetime(2026, 4, 8, 12, 0, tzinfo=UTC)
    task = client.post(
        "/tasks",
        json={"title": "Problem set", "estimated_minutes": 60, "task_type": "assignment"},
    ).json()
    created = client.post(
        "/calendar/blocks",
        json={
            "task_id": task["id"],
            "kind": "work_session",
            "title": "Problem set",
            "start_at": _iso(horizon_start - timedelta(minutes=30)),
            "end_at": _iso(horizon_start + timedelta(minutes=30)),
        },
    )
    assert created.status_code == 200
    state = client.get("/calendar/state").json()
    solved = client.post(
        "/calendar/solve",
        json={
            "horizon_start": _iso(horizon_start),
            "horizon_end": _iso(horizon_end),
            "profile": "balanced",
            "scope": "week",
            "expected_version": state["calendar_version"],
        },
    )
    assert solved.status_code == 200
    body = solved.json()
    assert body["solver_status"] in {"OPTIMAL", "FEASIBLE"}
    scheduled = 0
    for session in body["payload"]["sessions"]:
        if session.get("task_id") != task["id"]:
            continue
        start = datetime.fromisoformat(session["start"])
        end = datetime.fromisoformat(session["end"])
        scheduled += int((end - start).total_seconds() // 60)
    assert scheduled == 60
    approved = client.post(f"/calendar/proposals/{body['id']}/approve", json={})
    assert approved.status_code == 200
    kept = 0
    for block in client.get("/calendar/blocks").json():
        if block.get("task_id") != task["id"] or block.get("kind") != "work_session":
            continue
        start = datetime.fromisoformat(block["start_at"])
        end = datetime.fromisoformat(block["end_at"])
        kept += int((end - start).total_seconds() // 60)
    assert kept == 60


def test_recurring_overlap_does_not_duplicate_sessions(client):
    task = client.post("/tasks", json={"title": "Lab", "estimated_minutes": 60}).json()
    created = client.post(
        "/calendar/blocks",
        json={
            "task_id": task["id"],
            "kind": "work_session",
            "title": "Lab",
            "start_at": "2026-04-06T11:30:00+00:00",
            "end_at": "2026-04-06T12:30:00+00:00",
            "recurrence_rule": "FREQ=WEEKLY;COUNT=2",
        },
    )
    assert created.status_code == 200
    recurring_id = created.json()["id"]
    state = client.get("/calendar/state").json()
    solved = client.post(
        "/calendar/solve",
        json={
            "horizon_start": "2026-04-06T12:00:00+00:00",
            "horizon_end": "2026-04-20T12:00:00+00:00",
            "scope": "today",
            "expected_version": state["calendar_version"],
        },
    )
    assert solved.status_code == 200
    approved = client.post(f"/calendar/proposals/{solved.json()['id']}/approve", json={})
    assert approved.status_code == 200
    blocks = [
        block
        for block in client.get("/calendar/blocks").json()
        if block.get("task_id") == task["id"] and block.get("kind") == "work_session"
    ]
    kept_recurring = [block for block in blocks if block["id"] == recurring_id]
    extras = [block for block in blocks if block["id"] != recurring_id]
    assert not (kept_recurring and extras)


def test_short_today_horizon_does_not_duplicate_later_session(client):
    task = client.post("/tasks", json={"title": "Lab", "estimated_minutes": 60}).json()
    client.post(
        "/calendar/blocks",
        json={
            "kind": "work_session",
            "title": "Later lab",
            "task_id": task["id"],
            "start_at": "2026-04-06T19:00:00+00:00",
            "end_at": "2026-04-06T20:00:00+00:00",
        },
    )
    solved = client.post(
        "/calendar/solve",
        json={
            "horizon_start": "2026-04-06T12:00:00+00:00",
            "horizon_end": "2026-04-06T18:00:00+00:00",
            "scope": "today",
        },
    ).json()
    assert solved["solver_status"] in {"OPTIMAL", "FEASIBLE"}
    task_sessions = [s for s in solved["payload"]["sessions"] if s.get("task_id") == task["id"]]
    assert len(task_sessions) == 1
    assert task_sessions[0]["start"].startswith("2026-04-06T19:00:00")


def test_undo_after_restore_returns_to_pre_restore_state(client, db_session):
    from app.models.calendar import ScheduleSnapshot

    keep = client.post(
        "/calendar/blocks",
        json={
            "kind": "event",
            "title": "Keep",
            "start_at": "2026-04-06T13:00:00+00:00",
            "end_at": "2026-04-06T14:00:00+00:00",
        },
    )
    assert keep.status_code == 200
    later = client.post(
        "/calendar/blocks",
        json={
            "kind": "event",
            "title": "Later",
            "start_at": "2026-04-06T15:00:00+00:00",
            "end_at": "2026-04-06T16:00:00+00:00",
        },
    )
    assert later.status_code == 200
    empty = (
        db_session.query(ScheduleSnapshot)
        .filter(ScheduleSnapshot.reason == "pre_create_block")
        .order_by(ScheduleSnapshot.created_at.asc())
        .first()
    )
    assert empty is not None
    restored = client.post("/calendar/restore", json={"snapshot_id": str(empty.id)})
    assert restored.status_code == 200
    assert client.get("/calendar/blocks").json() == []
    undone = client.post("/calendar/undo")
    assert undone.status_code == 200
    titles = {b["title"] for b in client.get("/calendar/blocks").json()}
    assert titles == {"Keep", "Later"}


def test_failed_block_create_does_not_consume_undo(client, monkeypatch):
    created = client.post(
        "/calendar/blocks",
        json={
            "kind": "event",
            "title": "Keep",
            "start_at": "2026-04-06T13:00:00+00:00",
            "end_at": "2026-04-06T14:00:00+00:00",
        },
    )
    assert created.status_code == 200

    def boom(*_args, **_kwargs):
        raise ValueError("STALE_PROPOSAL")

    monkeypatch.setattr("app.services.calendar.bump_version", boom)
    failed = client.post(
        "/calendar/blocks",
        json={
            "kind": "event",
            "title": "Broken",
            "start_at": "2026-04-06T15:00:00+00:00",
            "end_at": "2026-04-06T16:00:00+00:00",
        },
    )
    assert failed.status_code == 409
    monkeypatch.undo()
    titles = {b["title"] for b in client.get("/calendar/blocks").json()}
    assert titles == {"Keep"}
    assert client.post("/calendar/undo").status_code == 200
    assert client.get("/calendar/blocks").json() == []


def test_restore_bumps_calendar_version(client, db_session):
    from app.models.calendar import ScheduleSnapshot

    client.post(
        "/calendar/blocks",
        json={
            "kind": "event",
            "title": "Keep",
            "start_at": "2026-04-06T13:00:00+00:00",
            "end_at": "2026-04-06T14:00:00+00:00",
        },
    )
    before = client.get("/calendar/state").json()["calendar_version"]
    snap = (
        db_session.query(ScheduleSnapshot)
        .filter(ScheduleSnapshot.reason == "pre_create_block")
        .order_by(ScheduleSnapshot.created_at.asc())
        .first()
    )
    restored = client.post("/calendar/restore", json={"snapshot_id": str(snap.id)})
    assert restored.status_code == 200
    assert restored.json()["calendar_version"] == before + 1
