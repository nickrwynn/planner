from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.learning.effectiveness import method_effectiveness
from app.learning.mastery import estimate_mastery
from app.learning.retention import retention_estimate
from app.models.user import User
from app.services import learning as learning_service


def test_skipped_and_failed_are_not_competence():
    report = estimate_mastery(
        [
            {"event_type": "assessment_passed", "outcome": "passed", "assistance_level": None},
            {"event_type": "activity_skipped", "outcome": "skipped"},
            {"event_type": "assessment_failed", "outcome": "failed"},
            {"event_type": "assessment_passed", "outcome": "passed", "assistance_level": "hint"},
        ]
    )
    assert report["independent_successes"] == 1
    assert report["assisted_successes"] == 1
    assert report["calibrated_probability"] is False
    assert "not a calibrated probability" in report["explanation"]


def test_incomplete_observation_is_not_completed():
    report = method_effectiveness(
        [
            {"method_id": "recall", "outcome": "completed", "independent": True, "competence_before": 0.2, "competence_after": 0.5},
            {"method_id": "recall", "outcome": "incomplete", "independent": False},
        ]
    )
    assert report[0]["completion_rate"] == 0.5


def test_rebuild_does_not_compound_stability(client, db_session):
    concept = client.post("/learning/graph/nodes", json={"node_type": "concept", "title": "Series"}).json()
    client.post(
        "/learning/events",
        json={"concept_id": concept["id"], "event_type": "concept_demonstrated", "outcome": "Passed"},
    )
    first = client.get(f"/learning/state/{concept['id']}").json()
    from uuid import UUID
    from app.models.user import User as UserModel

    user = db_session.query(UserModel).first()
    learning_service.rebuild_state(db_session, user=user, concept_id=UUID(concept["id"]))
    second = client.get(f"/learning/state/{concept['id']}").json()
    assert second["stability_hours"] == first["stability_hours"]
    assert second["retention"] <= first["retention"]


def test_retention_decays_and_physical_differs():
    now = datetime(2026, 4, 10, tzinfo=timezone.utc)
    last = now - timedelta(hours=24)
    declarative = retention_estimate(last_review_at=last, stability_hours=24, now=now, knowledge_kind="declarative")
    motor = retention_estimate(last_review_at=last, stability_hours=24, now=now, knowledge_kind="motor")
    assert 0 < declarative["retention"] < 1
    assert motor["retention"] > declarative["retention"]
    assert declarative["fsrs_evaluated"] is False


def test_graph_state_and_ownership(client, db_session):
    concept = client.post(
        "/learning/graph/nodes",
        json={"node_type": "concept", "title": "Eigenvectors", "provenance": "ai", "confidence": 0.6},
    )
    assert concept.status_code == 200
    cid = concept.json()["id"]
    skill = client.post("/learning/graph/nodes", json={"node_type": "skill", "title": "Diagonalize"}).json()
    edge = client.post(
        "/learning/graph/edges",
        json={"source_id": skill["id"], "target_id": cid, "rel_type": "requires", "provenance": "ai", "confidence": 0.5},
    )
    assert edge.status_code == 200
    corrected = client.patch(f"/learning/graph/nodes/{cid}", json={"title": "Eigenvectors and eigenvalues"})
    assert corrected.status_code == 200
    assert corrected.json()["user_corrected"] is True

    client.post(
        "/learning/events",
        json={"concept_id": cid, "event_type": "assessment_passed", "outcome": "passed"},
    )
    client.post(
        "/learning/events",
        json={"concept_id": cid, "event_type": "activity_skipped", "outcome": "skipped"},
    )
    state = client.get(f"/learning/state/{cid}")
    assert state.status_code == 200
    body = state.json()
    assert body["mastery"] >= 0
    assert body["retention"] >= 0
    assert body["calibrated_probability"] is False
    assert body["independent_successes"] == 1
    assert body["last_review_at"]
    assert body["stability_hours"] > 24
    rebuilt = client.get(f"/learning/state/{cid}").json()
    assert rebuilt["stability_hours"] == body["stability_hours"]

    client.post(
        "/learning/methods/observations",
        json={
            "method_id": "worked_example",
            "competence_before": 0.2,
            "competence_after": 0.6,
            "independent": True,
            "outcome": "completed",
        },
    )
    report = client.get("/learning/methods/effectiveness").json()
    assert report["methods"][0]["causal_claim"] is False
    assert report["methods"][0]["uncertainty"] > 0
    client.post(
        "/learning/methods/observations",
        json={
            "method_id": "worked_example",
            "competence_before": 0.6,
            "competence_after": 0.6,
            "independent": False,
            "outcome": "incomplete",
        },
    )
    report = client.get("/learning/methods/effectiveness").json()
    assert report["methods"][0]["n"] == 2
    assert report["methods"][0]["completion_rate"] == 0.5

    other = User(email="learn2@test.dev", name="learn2")
    db_session.add(other)
    db_session.commit()
    db_session.refresh(other)
    assert client.get(f"/learning/state/{cid}", headers={"X-User-Id": str(other.id)}).status_code == 404
    assert client.patch(
        f"/learning/graph/nodes/{cid}",
        json={"title": "Hijack"},
        headers={"X-User-Id": str(other.id)},
    ).status_code == 404


def test_successful_outcome_wins_over_failed_event_type(client):
    concept = client.post("/learning/graph/nodes", json={"node_type": "concept", "title": "Outcome"}).json()
    client.post(
        "/learning/events",
        json={"concept_id": concept["id"], "event_type": "assessment_failed", "outcome": "passed"},
    )
    state = client.get(f"/learning/state/{concept['id']}").json()
    assert state["last_review_at"]
    assert state["stability_hours"] > 24


def test_skipped_assessment_does_not_reduce_mastery(client):
    concept = client.post("/learning/graph/nodes", json={"node_type": "concept", "title": "Skipped quiz"}).json()
    client.post(
        "/learning/events",
        json={"concept_id": concept["id"], "event_type": "assessment_passed", "outcome": "passed"},
    )
    before = client.get(f"/learning/state/{concept['id']}").json()
    client.post(
        "/learning/events",
        json={"concept_id": concept["id"], "event_type": "assessment_failed", "outcome": "skipped"},
    )
    after = client.get(f"/learning/state/{concept['id']}").json()
    assert after["mastery"] == before["mastery"]
    assert "0 failures" in after["explanation"]
    assert after["stability_hours"] == before["stability_hours"]


def test_failed_assessment_without_outcome_reduces_mastery(client):
    concept = client.post("/learning/graph/nodes", json={"node_type": "concept", "title": "Failed quiz"}).json()
    client.post(
        "/learning/events",
        json={"concept_id": concept["id"], "event_type": "assessment_passed", "outcome": "passed"},
    )
    before = client.get(f"/learning/state/{concept['id']}").json()
    client.post(
        "/learning/events",
        json={"concept_id": concept["id"], "event_type": "assessment_failed"},
    )
    after = client.get(f"/learning/state/{concept['id']}").json()
    assert after["mastery"] < before["mastery"]
    assert "1 failures" in after["explanation"]
    assert after["stability_hours"] < before["stability_hours"]


def test_failed_success_event_does_not_refresh_retention(client):
    concept = client.post("/learning/graph/nodes", json={"node_type": "concept", "title": "Limits"}).json()
    client.post(
        "/learning/events",
        json={"concept_id": concept["id"], "event_type": "concept_demonstrated", "outcome": "failed"},
    )
    state = client.get(f"/learning/state/{concept['id']}").json()
    assert state["last_review_at"] is None
    assert state["stability_hours"] < 24


def test_future_event_time_is_rejected(client):
    concept = client.post("/learning/graph/nodes", json={"node_type": "concept", "title": "Future"}).json()
    future = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    rejected = client.post(
        "/learning/events",
        json={
            "concept_id": concept["id"],
            "event_type": "concept_demonstrated",
            "outcome": "passed",
            "occurred_at": future,
        },
    )
    assert rejected.status_code == 400


def test_state_read_rebuilds_from_stored_events(client, db_session):
    from uuid import UUID
    from app.models.learning import LearnerState
    from app.models.learning_event import LearningEvent
    from app.models.user import User as UserModel

    concept = client.post("/learning/graph/nodes", json={"node_type": "concept", "title": "Rebuild"}).json()
    user = db_session.query(UserModel).first()
    db_session.add(
        LearningEvent(
            user_id=user.id,
            concept_id=UUID(concept["id"]),
            event_type="concept_demonstrated",
            outcome="passed",
            occurred_at=datetime.now(timezone.utc),
        )
    )
    db_session.add(
        LearnerState(
            user_id=user.id,
            concept_id=UUID(concept["id"]),
            mastery=0.0,
            retention=0.0,
            stability_hours=24.0,
        )
    )
    db_session.commit()
    state = client.get(f"/learning/state/{concept['id']}").json()
    assert state["last_review_at"]
    assert state["stability_hours"] > 24
