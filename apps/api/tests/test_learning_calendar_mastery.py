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


def test_mastery_demand_uses_live_retention(client, db_session):
    from uuid import UUID
    from app.models.learning import LearnerState

    concept = client.post("/learning/graph/nodes", json={"node_type": "concept", "title": "Decay"}).json()
    client.post(
        "/learning/events",
        json={"concept_id": concept["id"], "event_type": "concept_demonstrated", "outcome": "passed"},
    )
    state = db_session.query(LearnerState).filter(LearnerState.concept_id == UUID(concept["id"])).one()
    state.mastery = 0.95
    state.retention = 0.99
    state.last_review_at = datetime.now(timezone.utc) - timedelta(days=10)
    state.stability_hours = 24.0
    db_session.add(state)
    db_session.commit()
    demand = client.get("/learning/demand?mastery_aware=true").json()
    reviews = [item for item in demand["items"] if item["kind"] == "review" and item["concept_id"] == concept["id"]]
    assert reviews
    assert reviews[0]["retention"] < 0.85


def test_past_review_does_not_suppress_later_review(client, db_session):
    from uuid import UUID
    from app.models.calendar import CalendarBlock
    from app.models.learning import LearnerState

    concept = client.post("/learning/graph/nodes", json={"node_type": "concept", "title": "Series"}).json()
    client.post(
        "/learning/events",
        json={"concept_id": concept["id"], "event_type": "assessment_failed", "outcome": "failed"},
    )
    start = datetime(2026, 4, 6, 12, 0, tzinfo=timezone.utc)
    first = client.post(
        "/calendar/from-learning/mastery",
        json={"horizon_start": start.isoformat(), "horizon_end": (start + timedelta(days=2)).isoformat(), "scope": "week"},
    )
    assert first.status_code == 200
    proposal_id = first.json()["alternatives"][0]["id"]
    approved = client.post(f"/calendar/proposals/{proposal_id}/approve")
    assert approved.status_code == 200
    blocks = [b for b in client.get("/calendar/blocks").json() if b["kind"] == "work_session"]
    assert blocks
    block = db_session.get(CalendarBlock, UUID(blocks[0]["id"]))
    block.completed = True
    block.start_at = datetime.now(timezone.utc) - timedelta(hours=2)
    block.end_at = datetime.now(timezone.utc) - timedelta(hours=1)
    db_session.add(block)
    state = db_session.query(LearnerState).filter(LearnerState.concept_id == UUID(concept["id"])).one()
    state.mastery = 0.4
    state.last_review_at = datetime.now(timezone.utc) - timedelta(days=8)
    state.stability_hours = 24.0
    db_session.add(state)
    db_session.commit()
    again = client.post(
        "/calendar/from-learning/mastery",
        json={
            "horizon_start": datetime.now(timezone.utc).isoformat(),
            "horizon_end": (datetime.now(timezone.utc) + timedelta(days=2)).isoformat(),
            "scope": "week",
        },
    )
    assert again.status_code == 200
    titles = {session["title"] for alt in again.json()["alternatives"] for session in alt["sessions"]}
    assert "Review session" in titles


def test_release_proposal_drops_future_review_session(client, db_session):
    from uuid import UUID
    from app.models.learning import LearnerState

    concept = client.post("/learning/graph/nodes", json={"node_type": "concept", "title": "Vectors"}).json()
    client.post(
        "/learning/events",
        json={"concept_id": concept["id"], "event_type": "assessment_failed", "outcome": "failed"},
    )
    start = datetime.now(timezone.utc) + timedelta(hours=3)
    first = client.post(
        "/calendar/from-learning/mastery",
        json={"horizon_start": start.isoformat(), "horizon_end": (start + timedelta(days=2)).isoformat(), "scope": "week"},
    )
    assert first.status_code == 200
    approved = client.post(f"/calendar/proposals/{first.json()['alternatives'][0]['id']}/approve")
    assert approved.status_code == 200
    assert any(b["title"] == "Review session" for b in client.get("/calendar/blocks").json())
    state = db_session.query(LearnerState).filter(LearnerState.concept_id == UUID(concept["id"])).one()
    state.mastery = 0.95
    state.retention = 0.99
    state.last_review_at = datetime.now(timezone.utc)
    state.stability_hours = 240.0
    db_session.add(state)
    db_session.commit()
    released = client.post(
        "/calendar/from-learning/mastery",
        json={
            "horizon_start": start.isoformat(),
            "horizon_end": (start + timedelta(days=2)).isoformat(),
            "scope": "week",
        },
    )
    assert released.status_code == 200
    body = released.json()
    assert any(item["kind"] == "release_time" for item in body["demand"]["items"])
    assert body["count"] >= 1
    for alt in body["alternatives"]:
        assert not any(session["title"] == "Review session" for session in alt["sessions"])


def test_release_keeps_in_progress_review(client, db_session):
    from uuid import UUID
    from app.models.calendar import CalendarBlock
    from app.models.learning import LearnerState

    concept = client.post("/learning/graph/nodes", json={"node_type": "concept", "title": "Matrices"}).json()
    client.post(
        "/learning/events",
        json={"concept_id": concept["id"], "event_type": "assessment_failed", "outcome": "failed"},
    )
    start = datetime.now(timezone.utc)
    first = client.post(
        "/calendar/from-learning/mastery",
        json={"horizon_start": start.isoformat(), "horizon_end": (start + timedelta(days=2)).isoformat(), "scope": "week"},
    )
    assert first.status_code == 200
    assert client.post(f"/calendar/proposals/{first.json()['alternatives'][0]['id']}/approve").status_code == 200
    review = next(block for block in client.get("/calendar/blocks").json() if block["title"] == "Review session")
    row = db_session.get(CalendarBlock, UUID(review["id"]))
    row.start_at = datetime.now(timezone.utc) - timedelta(minutes=10)
    row.end_at = datetime.now(timezone.utc) + timedelta(minutes=20)
    db_session.add(row)
    state = db_session.query(LearnerState).filter(LearnerState.concept_id == UUID(concept["id"])).one()
    state.mastery = 0.95
    state.retention = 0.99
    state.last_review_at = datetime.now(timezone.utc)
    state.stability_hours = 240.0
    db_session.add(state)
    db_session.commit()
    released = client.post(
        "/calendar/from-learning/mastery",
        json={
            "horizon_start": (datetime.now(timezone.utc) - timedelta(minutes=15)).isoformat(),
            "horizon_end": (datetime.now(timezone.utc) + timedelta(days=2)).isoformat(),
            "scope": "week",
        },
    )
    assert released.status_code == 200
    body = released.json()
    assert any(item["kind"] == "release_time" for item in body["demand"]["items"])
    assert body["count"] >= 1
    for alt in body["alternatives"]:
        assert any(session["title"] == "Review session" for session in alt["sessions"])


def test_stale_release_draft_does_not_delete_needed_review(client, db_session):
    from uuid import UUID
    from app.models.learning import LearnerState

    concept = client.post("/learning/graph/nodes", json={"node_type": "concept", "title": "Sequences"}).json()
    client.post(
        "/learning/events",
        json={"concept_id": concept["id"], "event_type": "assessment_failed", "outcome": "failed"},
    )
    start = datetime.now(timezone.utc) + timedelta(hours=3)
    first = client.post(
        "/calendar/from-learning/mastery",
        json={"horizon_start": start.isoformat(), "horizon_end": (start + timedelta(days=2)).isoformat(), "scope": "week"},
    )
    assert client.post(f"/calendar/proposals/{first.json()['alternatives'][0]['id']}/approve").status_code == 200
    state = db_session.query(LearnerState).filter(LearnerState.concept_id == UUID(concept["id"])).one()
    state.mastery = 0.95
    state.retention = 0.99
    state.last_review_at = datetime.now(timezone.utc)
    state.stability_hours = 240.0
    db_session.add(state)
    db_session.commit()
    released = client.post(
        "/calendar/from-learning/mastery",
        json={
            "horizon_start": start.isoformat(),
            "horizon_end": (start + timedelta(days=2)).isoformat(),
            "scope": "week",
        },
    )
    assert released.status_code == 200
    assert released.json()["count"] >= 1
    draft_id = released.json()["alternatives"][0]["id"]
    state = db_session.query(LearnerState).filter(LearnerState.concept_id == UUID(concept["id"])).one()
    state.mastery = 0.4
    state.retention = 0.4
    state.last_review_at = datetime.now(timezone.utc) - timedelta(days=8)
    state.stability_hours = 24.0
    db_session.add(state)
    db_session.commit()
    approved = client.post(f"/calendar/proposals/{draft_id}/approve")
    assert approved.status_code == 409
    assert approved.json()["detail"] == "STALE_PROPOSAL"
    assert any(block["title"] == "Review session" for block in client.get("/calendar/blocks").json())


def test_overlapping_commitment_moves_unlocked_review(client):
    concept = client.post("/learning/graph/nodes", json={"node_type": "concept", "title": "Integrals"}).json()
    client.post(
        "/learning/events",
        json={"concept_id": concept["id"], "event_type": "assessment_failed", "outcome": "failed"},
    )
    start = datetime.now(timezone.utc)
    end = start + timedelta(days=2)
    first = client.post(
        "/calendar/from-learning/mastery",
        json={"horizon_start": start.isoformat(), "horizon_end": end.isoformat(), "scope": "week"},
    )
    assert first.status_code == 200
    approved = client.post(f"/calendar/proposals/{first.json()['alternatives'][0]['id']}/approve")
    assert approved.status_code == 200
    review = next(block for block in client.get("/calendar/blocks").json() if block["title"] == "Review session")
    blocked = client.post(
        "/calendar/blocks",
        json={
            "kind": "fixed_commitment",
            "title": "Advisor meeting",
            "start_at": review["start_at"],
            "end_at": review["end_at"],
            "locked": True,
        },
    )
    assert blocked.status_code == 200
    again = client.post(
        "/calendar/from-learning/mastery",
        json={"horizon_start": start.isoformat(), "horizon_end": end.isoformat(), "scope": "week"},
    )
    assert again.status_code == 200
    body = again.json()
    assert body["count"] >= 1
    def _aware(value: str) -> datetime:
        parsed = datetime.fromisoformat(value)
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)

    meeting_start = _aware(review["start_at"])
    meeting_end = _aware(review["end_at"])
    for alt in body["alternatives"]:
        reviews = [session for session in alt["sessions"] if session["title"] == "Review session"]
        assert reviews
        for session in reviews:
            session_start = _aware(session["start"])
            session_end = _aware(session["end"])
            assert session_end <= meeting_start or session_start >= meeting_end


def test_mastery_route_returns_conflict_for_stale_version(client):
    start = datetime(2026, 4, 6, 12, 0, tzinfo=timezone.utc)
    res = client.post(
        "/calendar/from-learning/mastery",
        json={
            "horizon_start": start.isoformat(),
            "horizon_end": (start + timedelta(days=2)).isoformat(),
            "expected_version": 999,
        },
    )
    assert res.status_code == 409
    assert res.json()["detail"] == "STALE_PROPOSAL"
