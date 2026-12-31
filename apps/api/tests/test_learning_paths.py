from __future__ import annotations

from uuid import UUID

from app.models.course import Course
from app.models.learning_path import LearningPath
from app.models.user import User
from app.services.learning_paths import backfill_paths_for_user, ensure_path_for_course


def _mk_user(db_session, email: str) -> User:
    user = User(email=email, name=email.split("@", 1)[0])
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def test_create_nonacademic_path_without_course(client):
    res = client.post(
        "/learning-paths",
        json={
            "title": "Learn Piano",
            "description": "Beginner piano",
            "kind": "creative",
            "objectives": ["Play a simple song"],
            "weekly_minutes_budget": 360,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["title"] == "Learn Piano"
    assert body["legacy_course_id"] is None
    assert body["kind"] == "creative"
    assert body["objectives"] == ["Play a simple song"]
    listed = client.get("/learning-paths")
    assert listed.status_code == 200
    assert any(p["id"] == body["id"] for p in listed.json())


def test_manual_course_creates_academic_path(client):
    course = client.post("/courses", json={"name": "Linear Algebra", "code": "MATH 323"}).json()
    paths = client.get("/learning-paths").json()
    match = [p for p in paths if p["legacy_course_id"] == course["id"]]
    assert len(match) == 1
    assert match[0]["kind"] == "academic_course"
    assert match[0]["title"] == "Linear Algebra"
    assert match[0]["code"] == "MATH 323"


def test_course_update_syncs_path_facade(client):
    course = client.post("/courses", json={"name": "Old Name", "code": "CS1"}).json()
    client.patch(f"/courses/{course['id']}", json={"name": "New Name"})
    paths = client.get("/learning-paths").json()
    match = [p for p in paths if p["legacy_course_id"] == course["id"]][0]
    assert match["title"] == "New Name"


def test_course_delete_archives_path(client, db_session):
    course = client.post("/courses", json={"name": "Temp Course"}).json()
    paths = client.get("/learning-paths").json()
    path_id = [p for p in paths if p["legacy_course_id"] == course["id"]][0]["id"]
    deleted = client.delete(f"/courses/{course['id']}")
    assert deleted.status_code == 200
    archived = client.get("/learning-paths?include_archived=true").json()
    row = [p for p in archived if p["id"] == path_id][0]
    assert row["status"] == "archived"
    assert db_session.get(LearningPath, UUID(row["id"])) is not None


def test_learning_path_ownership(client, db_session):
    u1 = _mk_user(db_session, "path1@test.dev")
    u2 = _mk_user(db_session, "path2@test.dev")
    created = client.post(
        "/learning-paths",
        json={"title": "Private Path"},
        headers={"X-User-Id": str(u1.id)},
    )
    assert created.status_code == 200
    path_id = created.json()["id"]
    assert client.get(f"/learning-paths/{path_id}", headers={"X-User-Id": str(u2.id)}).status_code == 404
    assert (
        client.patch(
            f"/learning-paths/{path_id}",
            json={"title": "Hacked"},
            headers={"X-User-Id": str(u2.id)},
        ).status_code
        == 404
    )


def test_backfill_is_idempotent(db_session):
    user = _mk_user(db_session, "backfill@test.dev")
    course = Course(user_id=user.id, name="Existing Course", code="EX1")
    db_session.add(course)
    db_session.commit()
    db_session.refresh(course)
    first = backfill_paths_for_user(db_session, user=user)
    second = backfill_paths_for_user(db_session, user=user)
    assert first == 1
    assert second == 0
    ensure_path_for_course(db_session, course=course)
    db_session.commit()
    paths = db_session.query(LearningPath).filter(LearningPath.legacy_course_id == course.id).all()
    assert len(paths) == 1


def test_path_create_does_not_create_course_or_enrollment(client):
    before = client.get("/courses").json()
    client.post("/learning-paths", json={"title": "Learn Spanish"})
    after = client.get("/courses").json()
    assert len(after) == len(before)
