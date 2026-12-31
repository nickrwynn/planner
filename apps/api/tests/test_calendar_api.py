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
