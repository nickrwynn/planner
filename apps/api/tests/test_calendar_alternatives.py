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
    tasks = {task["title"]: task["id"] for task in client.get("/tasks").json()}
    assert "Study programming" in tasks
    blocks = client.get("/calendar/blocks").json()
    assert any(b["kind"] == "work_session" and b["task_id"] == tasks["Study programming"] for b in blocks)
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


def test_sleep_request_does_not_lower_existing_minimum(client):
    patched = client.patch("/calendar/state", json={"min_sleep_minutes": 540})
    assert patched.status_code == 200
    res = client.post(
        "/calendar/alternatives",
        json={
            "horizon_start": "2026-04-06T12:00:00+00:00",
            "horizon_end": "2026-04-08T12:00:00+00:00",
            "text": "I need eight hours of sleep.",
            "scope": "week",
        },
    )
    assert res.status_code == 200
    assert client.get("/calendar/state").json()["min_sleep_minutes"] == 540
    proposal_id = res.json()["alternatives"][0]["id"]
    approved = client.post(f"/calendar/proposals/{proposal_id}/approve")
    assert approved.status_code == 200
    assert client.get("/calendar/state").json()["min_sleep_minutes"] == 540


def test_duration_multiplier_does_not_double_unrelated_tasks(client):
    client.post("/tasks", json={"title": "Essay", "estimated_minutes": 60, "task_type": "assignment"})
    client.post("/tasks", json={"title": "Lab report", "estimated_minutes": 60, "task_type": "assignment"})
    res = client.post(
        "/calendar/alternatives",
        json={
            "horizon_start": "2026-04-06T08:00:00+00:00",
            "horizon_end": "2026-04-08T20:00:00+00:00",
            "text": "My assignment is taking twice as long as expected.",
            "scope": "week",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["count"] >= 1
    for alt in body["alternatives"]:
        minutes = {}
        for session in alt["sessions"]:
            if session.get("task_id"):
                minutes[session["title"]] = minutes.get(session["title"], 0) + int(
                    (datetime.fromisoformat(session["end"]) - datetime.fromisoformat(session["start"])).total_seconds() // 60
                )
        assert minutes.get("Essay", 0) <= 60
        assert minutes.get("Lab report", 0) <= 60


def _session_minutes(alternatives: list[dict]) -> dict[str, int]:
    minutes: dict[str, int] = {}
    for session in alternatives[0]["sessions"]:
        if session.get("task_id"):
            minutes[session["title"]] = minutes.get(session["title"], 0) + int(
                (datetime.fromisoformat(session["end"]) - datetime.fromisoformat(session["start"])).total_seconds() // 60
            )
    return minutes


def test_unnamed_assignment_duration_uses_task_type(client):
    client.post("/tasks", json={"title": "Essay", "estimated_minutes": 60, "task_type": "assignment"})
    client.post("/tasks", json={"title": "Chapter notes", "estimated_minutes": 60, "task_type": "reading"})
    res = client.post(
        "/calendar/alternatives",
        json={
            "horizon_start": "2026-04-06T08:00:00+00:00",
            "horizon_end": "2026-04-08T20:00:00+00:00",
            "text": "My assignment is taking twice as long as expected.",
            "scope": "week",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["count"] >= 1
    minutes = _session_minutes(body["alternatives"])
    assert minutes.get("Essay", 0) >= 120
    assert minutes.get("Chapter notes", 0) <= 60


def test_duration_matching_ignores_incidental_titles(client):
    client.post("/tasks", json={"title": "long", "estimated_minutes": 60, "task_type": "other"})
    client.post("/tasks", json={"title": "Expected", "estimated_minutes": 60, "task_type": "other"})
    client.post("/tasks", json={"title": "Essay", "estimated_minutes": 60, "task_type": "assignment"})
    res = client.post(
        "/calendar/alternatives",
        json={
            "horizon_start": "2026-04-06T08:00:00+00:00",
            "horizon_end": "2026-04-08T20:00:00+00:00",
            "text": "My assignment is taking twice as long as expected.",
            "scope": "week",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["count"] >= 1
    minutes = _session_minutes(body["alternatives"])
    assert minutes.get("long", 0) <= 60
    assert minutes.get("Expected", 0) <= 60
    assert minutes.get("Essay", 0) >= 120


def test_parsed_tasks_do_not_capture_duration_multiplier(client):
    client.post("/tasks", json={"title": "Essay", "estimated_minutes": 60, "task_type": "assignment"})
    res = client.post(
        "/calendar/alternatives",
        json={
            "horizon_start": "2026-04-06T08:00:00+00:00",
            "horizon_end": "2026-04-12T20:00:00+00:00",
            "text": "My assignment is taking twice as long as expected. I want to study programming six hours per week.",
            "scope": "week",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["count"] >= 1
    minutes = _session_minutes(body["alternatives"])
    assert minutes.get("Essay", 0) >= 120
    assert minutes.get("Study programming", 0) <= 360


def test_parsed_today_scope_overrides_week_button(client):
    res = client.post(
        "/calendar/alternatives",
        json={
            "horizon_start": "2026-04-06T08:00:00+00:00",
            "horizon_end": "2026-04-13T08:00:00+00:00",
            "text": "Clear my evening without missing any deadlines. I want to study programming six hours per week.",
            "scope": "week",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["count"] >= 1
    proposal = client.get(f"/calendar/proposals/{body['alternatives'][0]['id']}").json()
    assert proposal["payload"]["pending_intent"]["scope"] == "today"
    day_end = datetime.fromisoformat(proposal["payload"]["horizon_end"])
    for session in body["alternatives"][0]["sessions"]:
        assert datetime.fromisoformat(session["end"]) <= day_end


def test_saturday_window_is_stored_on_the_draft(client):
    res = client.post(
        "/calendar/alternatives",
        json={
            "horizon_start": "2026-04-06T12:00:00+00:00",
            "horizon_end": "2026-04-12T12:00:00+00:00",
            "text": "Keep Saturday afternoon free. I want to study programming six hours per week.",
            "scope": "week",
        },
    )
    assert res.status_code == 200
    payload = client.get(f"/calendar/proposals/{res.json()['alternatives'][0]['id']}").json()["payload"]
    saturday = next(item for item in payload["pending_intent"]["constraints"] if item["type"] == "keep_free")
    assert saturday["start_at"]
    assert saturday["end_at"]


def test_failed_approval_rolls_back_intent_writes(client, monkeypatch):
    before = client.get("/calendar/state").json()
    res = client.post(
        "/calendar/alternatives",
        json={
            "horizon_start": "2026-04-06T12:00:00+00:00",
            "horizon_end": "2026-04-08T12:00:00+00:00",
            "text": "I want to study programming six hours per week. Keep Saturday afternoon free. I have an appointment tomorrow at 2 PM.",
            "scope": "week",
        },
    )
    assert res.status_code == 200
    proposal_id = res.json()["alternatives"][0]["id"]

    def boom(*_args, **_kwargs):
        raise RuntimeError("approve failed")

    monkeypatch.setattr("app.services.calendar.bump_version", boom)
    try:
        failed = client.post(f"/calendar/proposals/{proposal_id}/approve")
        assert failed.status_code >= 400
    except RuntimeError as exc:
        assert "approve failed" in str(exc)
    assert "Study programming" not in {task["title"] for task in client.get("/tasks").json()}
    titles = {block["title"] for block in client.get("/calendar/blocks").json()}
    assert "Saturday afternoon free" not in titles
    assert "Appointment" not in titles
    assert client.get("/calendar/state").json()["calendar_version"] == before["calendar_version"]
    assert client.get(f"/calendar/proposals/{proposal_id}").json()["status"] == "draft"


def test_duration_clause_ignores_titles_in_other_sentences(client):
    client.post("/tasks", json={"title": "Essay", "estimated_minutes": 60, "task_type": "assignment"})
    client.post("/tasks", json={"title": "Lab report", "estimated_minutes": 60, "task_type": "other"})
    res = client.post(
        "/calendar/alternatives",
        json={
            "horizon_start": "2026-04-06T08:00:00+00:00",
            "horizon_end": "2026-04-08T20:00:00+00:00",
            "text": "My assignment is taking twice as long as expected. Lab report is due Friday.",
            "scope": "week",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["count"] >= 1
    minutes = _session_minutes(body["alternatives"])
    assert minutes.get("Essay", 0) >= 120
    assert minutes.get("Lab report", 0) <= 60


def test_duration_clause_does_not_double_unrelated_assignment_title(client):
    client.post("/tasks", json={"title": "Essay", "estimated_minutes": 60, "task_type": "assignment"})
    client.post("/tasks", json={"title": "Lab report", "estimated_minutes": 60, "task_type": "assignment"})
    res = client.post(
        "/calendar/alternatives",
        json={
            "horizon_start": "2026-04-06T08:00:00+00:00",
            "horizon_end": "2026-04-08T20:00:00+00:00",
            "text": "My assignment is taking twice as long as expected. Lab report is due Friday.",
            "scope": "week",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["count"] >= 1
    minutes = _session_minutes(body["alternatives"])
    assert minutes.get("Lab report", 0) <= 60
    assert minutes.get("Essay", 0) <= 60


def test_approved_duration_change_survives_replan(client):
    task = client.post(
        "/tasks", json={"title": "Essay", "estimated_minutes": 60, "task_type": "assignment"}
    ).json()
    res = client.post(
        "/calendar/alternatives",
        json={
            "horizon_start": "2026-04-06T08:00:00+00:00",
            "horizon_end": "2026-04-08T20:00:00+00:00",
            "text": "My assignment is taking twice as long as expected.",
            "scope": "week",
        },
    )
    assert res.status_code == 200
    proposal_id = res.json()["alternatives"][0]["id"]
    approved = client.post(f"/calendar/proposals/{proposal_id}/approve")
    assert approved.status_code == 200
    saved = client.get(f"/tasks/{task['id']}").json()
    assert saved["estimated_minutes"] == 120
    replanned = client.post(
        "/calendar/solve",
        json={
            "horizon_start": "2026-04-06T08:00:00+00:00",
            "horizon_end": "2026-04-08T20:00:00+00:00",
            "scope": "week",
        },
    )
    assert replanned.status_code == 200
    minutes = 0
    for session in (replanned.json().get("payload") or {}).get("sessions") or []:
        if session.get("task_id") == task["id"]:
            minutes += int(
                (datetime.fromisoformat(session["end"]) - datetime.fromisoformat(session["start"])).total_seconds() // 60
            )
    assert minutes >= 120


def test_undo_removes_approved_intent_tasks(client):
    res = client.post(
        "/calendar/alternatives",
        json={
            "horizon_start": "2026-04-06T12:00:00+00:00",
            "horizon_end": "2026-04-08T12:00:00+00:00",
            "text": "I want to study programming six hours per week.",
            "scope": "week",
        },
    )
    assert res.status_code == 200
    proposal_id = res.json()["alternatives"][0]["id"]
    approved = client.post(f"/calendar/proposals/{proposal_id}/approve")
    assert approved.status_code == 200
    assert "Study programming" in {task["title"] for task in client.get("/tasks").json()}
    undone = client.post("/calendar/undo")
    assert undone.status_code == 200
    assert "Study programming" not in {task["title"] for task in client.get("/tasks").json()}
    assert not any(block["kind"] == "work_session" for block in client.get("/calendar/blocks").json())


def test_same_sentence_incidental_title_does_not_capture_duration(client):
    client.post("/tasks", json={"title": "Essay", "estimated_minutes": 60, "task_type": "assignment"})
    client.post("/tasks", json={"title": "Chemistry", "estimated_minutes": 60, "task_type": "other"})
    res = client.post(
        "/calendar/alternatives",
        json={
            "horizon_start": "2026-04-06T08:00:00+00:00",
            "horizon_end": "2026-04-08T20:00:00+00:00",
            "text": "My assignment is taking twice as long as expected after Chemistry.",
            "scope": "week",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["count"] >= 1
    minutes = _session_minutes(body["alternatives"])
    assert minutes.get("Essay", 0) >= 120
    assert minutes.get("Chemistry", 0) <= 60


def test_null_estimate_duration_is_persisted_on_approve(client):
    task = client.post("/tasks", json={"title": "Essay", "task_type": "assignment"}).json()
    assert task.get("estimated_minutes") in {None, 0} or task.get("estimated_minutes") is None
    res = client.post(
        "/calendar/alternatives",
        json={
            "horizon_start": "2026-04-06T08:00:00+00:00",
            "horizon_end": "2026-04-08T20:00:00+00:00",
            "text": "My assignment is taking twice as long as expected.",
            "scope": "week",
        },
    )
    assert res.status_code == 200
    proposal_id = res.json()["alternatives"][0]["id"]
    approved = client.post(f"/calendar/proposals/{proposal_id}/approve")
    assert approved.status_code == 200
    saved = client.get(f"/tasks/{task['id']}").json()
    assert saved["estimated_minutes"] == 120


def test_approved_duration_keeps_preserved_effort(client):
    task = client.post(
        "/tasks", json={"title": "Essay", "estimated_minutes": 60, "task_type": "assignment"}
    ).json()
    locked = client.post(
        "/calendar/blocks",
        json={
            "kind": "work_session",
            "title": "Essay",
            "task_id": task["id"],
            "start_at": "2026-04-06T09:00:00+00:00",
            "end_at": "2026-04-06T09:30:00+00:00",
            "locked": True,
        },
    )
    assert locked.status_code == 200
    res = client.post(
        "/calendar/alternatives",
        json={
            "horizon_start": "2026-04-06T08:00:00+00:00",
            "horizon_end": "2026-04-08T20:00:00+00:00",
            "text": "My assignment is taking twice as long as expected.",
            "scope": "week",
        },
    )
    assert res.status_code == 200
    proposal_id = res.json()["alternatives"][0]["id"]
    approved = client.post(f"/calendar/proposals/{proposal_id}/approve")
    assert approved.status_code == 200
    saved = client.get(f"/tasks/{task['id']}").json()
    assert saved["estimated_minutes"] == 90
    replanned = client.post(
        "/calendar/solve",
        json={
            "horizon_start": "2026-04-06T08:00:00+00:00",
            "horizon_end": "2026-04-08T20:00:00+00:00",
            "scope": "week",
        },
    )
    assert replanned.status_code == 200
    minutes = 0
    for session in (replanned.json().get("payload") or {}).get("sessions") or []:
        if session.get("task_id") == task["id"] and not session.get("locked"):
            minutes += int(
                (datetime.fromisoformat(session["end"]) - datetime.fromisoformat(session["start"])).total_seconds() // 60
            )
    assert minutes >= 60


def test_approval_keeps_draft_duration_targets(client):
    essay = client.post(
        "/tasks", json={"title": "Essay", "estimated_minutes": 60, "task_type": "assignment"}
    ).json()
    lab = client.post(
        "/tasks", json={"title": "Lab report", "estimated_minutes": 60, "task_type": "other"}
    ).json()
    res = client.post(
        "/calendar/alternatives",
        json={
            "horizon_start": "2026-04-06T08:00:00+00:00",
            "horizon_end": "2026-04-08T20:00:00+00:00",
            "text": "My assignment is taking twice as long as expected.",
            "scope": "week",
        },
    )
    assert res.status_code == 200
    proposal_id = res.json()["alternatives"][0]["id"]
    patched = client.patch(f"/tasks/{lab['id']}", json={"task_type": "assignment"})
    assert patched.status_code == 200
    approved = client.post(f"/calendar/proposals/{proposal_id}/approve")
    assert approved.status_code == 200
    saved = client.get(f"/tasks/{essay['id']}").json()
    assert saved["estimated_minutes"] == 120
    assert client.get(f"/tasks/{lab['id']}").json()["estimated_minutes"] == 60


def test_undo_does_not_rewrite_later_task_estimate_edits(client):
    essay = client.post(
        "/tasks", json={"title": "Essay", "estimated_minutes": 60, "task_type": "assignment"}
    ).json()
    notes = client.post(
        "/tasks", json={"title": "Chapter notes", "estimated_minutes": 45, "task_type": "reading"}
    ).json()
    res = client.post(
        "/calendar/alternatives",
        json={
            "horizon_start": "2026-04-06T08:00:00+00:00",
            "horizon_end": "2026-04-08T20:00:00+00:00",
            "text": "My assignment is taking twice as long as expected.",
            "scope": "week",
        },
    )
    assert res.status_code == 200
    proposal_id = res.json()["alternatives"][0]["id"]
    approved = client.post(f"/calendar/proposals/{proposal_id}/approve")
    assert approved.status_code == 200
    patched = client.patch(f"/tasks/{notes['id']}", json={"estimated_minutes": 75})
    assert patched.status_code == 200
    undone = client.post("/calendar/undo")
    assert undone.status_code == 200
    assert client.get(f"/tasks/{essay['id']}").json()["estimated_minutes"] == 60
    assert client.get(f"/tasks/{notes['id']}").json()["estimated_minutes"] == 75


def test_duration_subject_matches_twice_as_long_without_taking(client):
    client.post("/tasks", json={"title": "Essay", "estimated_minutes": 60, "task_type": "assignment"})
    client.post("/tasks", json={"title": "Chemistry", "estimated_minutes": 60, "task_type": "other"})
    res = client.post(
        "/calendar/alternatives",
        json={
            "horizon_start": "2026-04-06T08:00:00+00:00",
            "horizon_end": "2026-04-08T20:00:00+00:00",
            "text": "My assignment is twice as long as expected after Chemistry.",
            "scope": "week",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["count"] >= 1
    minutes = _session_minutes(body["alternatives"])
    assert minutes.get("Essay", 0) >= 120
    assert minutes.get("Chemistry", 0) <= 60


def test_named_done_task_does_not_double_remaining_work(client):
    lab = client.post(
        "/tasks", json={"title": "Lab report", "estimated_minutes": 60, "task_type": "assignment"}
    ).json()
    essay = client.post(
        "/tasks", json={"title": "Essay", "estimated_minutes": 60, "task_type": "other"}
    ).json()
    done = client.patch(f"/tasks/{lab['id']}", json={"status": "done"})
    assert done.status_code == 200
    res = client.post(
        "/calendar/alternatives",
        json={
            "horizon_start": "2026-04-06T08:00:00+00:00",
            "horizon_end": "2026-04-08T20:00:00+00:00",
            "text": "Lab report is taking twice as long as expected.",
            "scope": "week",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["count"] >= 1
    minutes = _session_minutes(body["alternatives"])
    assert minutes.get("Essay", 0) <= 60
    proposal = client.get(f"/calendar/proposals/{body['alternatives'][0]['id']}").json()
    assert proposal["payload"]["pending_intent"]["duration_target_ids"] == []
    assert essay["id"] not in (proposal["payload"]["pending_intent"].get("duration_target_ids") or [])


def test_empty_duration_targets_are_not_recomputed_on_approve(client):
    essay = client.post(
        "/tasks", json={"title": "Essay", "estimated_minutes": 60, "task_type": "assignment"}
    ).json()
    lab = client.post(
        "/tasks", json={"title": "Lab report", "estimated_minutes": 60, "task_type": "assignment"}
    ).json()
    res = client.post(
        "/calendar/alternatives",
        json={
            "horizon_start": "2026-04-06T08:00:00+00:00",
            "horizon_end": "2026-04-08T20:00:00+00:00",
            "text": "My assignment is taking twice as long as expected.",
            "scope": "week",
        },
    )
    assert res.status_code == 200
    proposal_id = res.json()["alternatives"][0]["id"]
    proposal = client.get(f"/calendar/proposals/{proposal_id}").json()
    assert proposal["payload"]["pending_intent"]["duration_target_ids"] == []
    patched = client.patch(f"/tasks/{lab['id']}", json={"task_type": "other"})
    assert patched.status_code == 200
    approved = client.post(f"/calendar/proposals/{proposal_id}/approve")
    assert approved.status_code == 200
    assert client.get(f"/tasks/{essay['id']}").json()["estimated_minutes"] == 60
    assert client.get(f"/tasks/{lab['id']}").json()["estimated_minutes"] == 60


def test_approval_persists_draft_duration_estimate(client):
    task = client.post(
        "/tasks", json={"title": "Essay", "estimated_minutes": 60, "task_type": "assignment"}
    ).json()
    res = client.post(
        "/calendar/alternatives",
        json={
            "horizon_start": "2026-04-06T08:00:00+00:00",
            "horizon_end": "2026-04-08T20:00:00+00:00",
            "text": "My assignment is taking twice as long as expected.",
            "scope": "week",
        },
    )
    assert res.status_code == 200
    proposal_id = res.json()["alternatives"][0]["id"]
    proposal = client.get(f"/calendar/proposals/{proposal_id}").json()
    assert proposal["payload"]["pending_intent"]["duration_estimates"][task["id"]] == 120
    patched = client.patch(f"/tasks/{task['id']}", json={"estimated_minutes": 50})
    assert patched.status_code == 200
    approved = client.post(f"/calendar/proposals/{proposal_id}/approve")
    assert approved.status_code == 200
    assert client.get(f"/tasks/{task['id']}").json()["estimated_minutes"] == 120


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
