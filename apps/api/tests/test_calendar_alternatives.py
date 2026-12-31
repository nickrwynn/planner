from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.scheduling.alternatives import generate_alternatives
from app.scheduling.types import Interval, SchedulableTask, SchedulingProblem


UTC = timezone.utc


def _problem(**kwargs) -> SchedulingProblem:
    start = datetime(2026, 4, 6, 12, 0, tzinfo=UTC)
    end = datetime(2026, 4, 8, 12, 0, tzinfo=UTC)
    defaults = dict(horizon_start=start, horizon_end=end, timezone="UTC", timeout_seconds=5.0)
    defaults.update(kwargs)
    return SchedulingProblem(**defaults)


def test_alternatives_are_diverse_or_single():
    problem = _problem(
        tasks=[
            SchedulableTask(task_id="a", title="A", remaining_minutes=120, splittable=True),
            SchedulableTask(task_id="b", title="B", remaining_minutes=90, splittable=True, priority=3),
        ]
    )
    result = generate_alternatives(problem)
    assert result["count"] >= 1
    signatures = []
    for alt in result["alternatives"]:
        sig = tuple((s["task_id"], s["start"], s["end"]) for s in alt["sessions"])
        signatures.append(sig)
        assert alt["validation"]["ok"] is True
    assert len(signatures) == len(set(signatures))
    if result["count"] == 1:
        assert result["message"] and "Only one feasible" in result["message"]


def test_find_a_spot_alternatives_move_nothing():
    start = datetime(2026, 4, 6, 12, 0, tzinfo=UTC)
    existing = Interval(
        start=start + timedelta(hours=1),
        end=start + timedelta(hours=2),
        title="Existing",
        task_id="old",
        block_id="ex-1",
        kind="work_session",
    )
    problem = _problem(
        tasks=[SchedulableTask(task_id="new", title="New", remaining_minutes=60)],
        existing_sessions=[existing],
        scope="find_a_spot",
        insert_task_ids=["new"],
    )
    result = generate_alternatives(problem, profiles=["balanced", "front_loaded"])
    assert result["count"] >= 1
    for alt in result["alternatives"]:
        match = [s for s in alt["sessions"] if s.get("block_id") == "ex-1"]
        assert match
        assert match[0]["start"] == existing.start.isoformat()


def test_alternatives_api_creates_drafts_not_commits(client):
    horizon_start = datetime(2026, 4, 6, 12, 0, tzinfo=UTC)
    horizon_end = datetime(2026, 4, 8, 12, 0, tzinfo=UTC)
    res = client.post(
        "/calendar/alternatives",
        json={
            "horizon_start": horizon_start.isoformat(),
            "horizon_end": horizon_end.isoformat(),
            "text": "I want to study programming six hours per week.",
            "scope": "week",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["count"] >= 1
    blocks = client.get("/calendar/blocks").json()
    assert not any(b["kind"] == "work_session" for b in blocks)
    proposal_id = body["alternatives"][0]["id"]
    rejected = client.post(f"/calendar/proposals/{proposal_id}/reject")
    assert rejected.status_code == 200
    blocks = client.get("/calendar/blocks").json()
    assert not any(b["kind"] == "work_session" for b in blocks)
    titles = {task["title"] for task in client.get("/tasks").json()}
    assert "Study programming" not in titles


def test_alternatives_intent_stays_draft_until_approve(client):
    horizon_start = datetime(2026, 4, 6, 12, 0, tzinfo=UTC)
    horizon_end = datetime(2026, 4, 8, 12, 0, tzinfo=UTC)
    before_state = client.get("/calendar/state").json()
    res = client.post(
        "/calendar/alternatives",
        json={
            "horizon_start": horizon_start.isoformat(),
            "horizon_end": horizon_end.isoformat(),
            "text": "I want to study programming six hours per week. Keep Saturday afternoon free.",
            "scope": "week",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["count"] >= 1
    assert "Study programming" not in {task["title"] for task in client.get("/tasks").json()}
    assert client.get("/calendar/blocks").json() == []
    assert client.get("/calendar/state").json()["calendar_version"] == before_state["calendar_version"]
    proposal_id = body["alternatives"][0]["id"]
    payload = client.get(f"/calendar/proposals/{proposal_id}").json()["payload"]
    assert payload["horizon_start"]
    assert payload["horizon_end"]
    approved = client.post(f"/calendar/proposals/{proposal_id}/approve")
    assert approved.status_code == 200
    assert "Study programming" in {task["title"] for task in client.get("/tasks").json()}
    blocks = client.get("/calendar/blocks").json()
    assert any(b["kind"] == "work_session" for b in blocks)
    assert any(b["title"] == "Saturday afternoon free" for b in blocks)


def test_alternatives_reject_stale_expected_version(client):
    client.post("/calendar/blocks", json={
        "kind": "event",
        "title": "Busy",
        "start_at": "2026-04-06T13:00:00+00:00",
        "end_at": "2026-04-06T14:00:00+00:00",
    })
    res = client.post(
        "/calendar/alternatives",
        json={
            "horizon_start": "2026-04-06T12:00:00+00:00",
            "horizon_end": "2026-04-08T12:00:00+00:00",
            "scope": "week",
            "expected_version": 1,
        },
    )
    assert res.status_code == 409
    assert res.json()["detail"] == "STALE_PROPOSAL"


def test_thursday_deadline_caps_intent_sessions(client):
    from app.scheduling.intent import parse_intent

    parsed = parse_intent("I need to finish everything by Thursday.")
    deadline = datetime.fromisoformat(parsed.constraints[0]["due_at"])
    start = deadline - timedelta(days=3)
    res = client.post(
        "/calendar/alternatives",
        json={
            "horizon_start": start.isoformat(),
            "horizon_end": (deadline + timedelta(days=2)).isoformat(),
            "text": "Finish everything by Thursday. I want to study programming six hours per week.",
            "scope": "week",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["count"] >= 1
    for alt in body["alternatives"]:
        for session in alt["sessions"]:
            assert datetime.fromisoformat(session["end"]) <= deadline


def test_reschedule_scope_required(client):
    res = client.post(
        "/calendar/reschedule",
        json={
            "horizon_start": "2026-04-06T12:00:00+00:00",
            "horizon_end": "2026-04-07T12:00:00+00:00",
            "scope": "nope",
        },
    )
    assert res.status_code == 400
