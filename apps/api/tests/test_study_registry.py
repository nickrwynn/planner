from __future__ import annotations

from app.models.user import User


def test_six_stages_are_ordered(client):
    res = client.get("/study-stages")
    assert res.status_code == 200
    keys = [row["key"] for row in res.json()]
    assert keys == [
        "orientation",
        "acquisition",
        "comprehension",
        "application",
        "consolidation",
        "retention_transfer",
    ]


def test_quiz_supports_multiple_stages(client):
    methods = client.get("/study-methods").json()
    quiz = [m for m in methods if m["method_id"] == "quiz"][0]
    assert "orientation" in quiz["supported_stages"]
    assert "retention_transfer" in quiz["supported_stages"]
    assert quiz["version"] == 1


def test_default_templates_cover_subject_families(client):
    templates = client.get("/study-templates").json()
    families = {t["subject_family"] for t in templates if t["is_default"]}
    for family in [
        "general",
        "mathematics",
        "computer_science",
        "engineering",
        "science",
        "humanities",
        "languages",
        "professional",
        "certification",
        "creative",
        "physical",
        "exam_prep",
    ]:
        assert family in families
    general = [t for t in templates if t["subject_family"] == "general"][0]
    detail = client.get(f"/study-templates/{general['id']}").json()
    assert [s["key"] for s in detail["stages"]] == [
        "orientation",
        "acquisition",
        "comprehension",
        "application",
        "consolidation",
        "retention_transfer",
    ]
    assert any(m["method_id"] == "quiz" for m in detail["stages"][0]["methods"])


def test_learning_event_records_assistance_and_duration(client):
    created = client.post(
        "/learning-events",
        json={
            "event_type": "assessment_attempt",
            "method_id": "quiz",
            "method_version": 1,
            "stage_key": "consolidation",
            "assistance_level": "independent",
            "active_duration_ms": 45000,
            "score": 0.8,
        },
    )
    assert created.status_code == 200
    rows = client.get("/learning-events").json()
    assert rows[0]["assistance_level"] == "independent"
    assert rows[0]["active_duration_ms"] == 45000


def test_learning_events_are_owned(client, db_session):
    u1 = User(email="evt1@test.dev", name="evt1")
    u2 = User(email="evt2@test.dev", name="evt2")
    db_session.add_all([u1, u2])
    db_session.commit()
    db_session.refresh(u1)
    db_session.refresh(u2)
    client.post(
        "/learning-events",
        json={"event_type": "method_started", "method_id": "summarize"},
        headers={"X-User-Id": str(u1.id)},
    )
    other = client.get("/learning-events", headers={"X-User-Id": str(u2.id)})
    assert other.status_code == 200
    assert other.json() == []
