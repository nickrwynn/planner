from __future__ import annotations

from uuid import UUID

from app.models.course import Course
from app.models.integration_credential import IntegrationCredential
from app.models.learning_path import LearningPath
from app.models.notebook import Notebook
from app.models.resource import Resource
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
    resource = client.post(
        "/resources",
        json={"title": "Keep notes", "course_id": course["id"], "resource_type": "note"},
    )
    assert resource.status_code == 200
    notebook = client.post("/notebooks", json={"title": "Keep notebook", "course_id": course["id"]})
    assert notebook.status_code == 200
    paths = client.get("/learning-paths").json()
    path_id = [p for p in paths if p["legacy_course_id"] == course["id"]][0]["id"]
    deleted = client.delete(f"/courses/{course['id']}")
    assert deleted.status_code == 200
    archived = client.get("/learning-paths?include_archived=true").json()
    row = [p for p in archived if p["id"] == path_id][0]
    assert row["status"] == "archived"
    assert db_session.get(LearningPath, UUID(row["id"])) is not None
    kept_resource = db_session.get(Resource, UUID(resource.json()["id"]))
    kept_notebook = db_session.get(Notebook, UUID(notebook.json()["id"]))
    assert kept_resource is not None
    assert kept_notebook is not None
    assert kept_resource.learning_path_id == UUID(path_id)
    assert kept_notebook.learning_path_id == UUID(path_id)
    assert kept_resource.course_id is None
    assert kept_notebook.course_id is None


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


def test_archived_academic_path_stays_archived(client):
    course = client.post("/courses", json={"name": "Archive Me"}).json()
    path = [p for p in client.get("/learning-paths").json() if p["legacy_course_id"] == course["id"]][0]
    archived = client.post(f"/learning-paths/{path['id']}/archive")
    assert archived.status_code == 200
    listed = client.get("/learning-paths").json()
    assert all(p["id"] != path["id"] for p in listed)
    again = client.get(f"/learning-paths/{path['id']}").json()
    assert again["status"] == "archived"
    client.patch(f"/courses/{course['id']}", json={"name": "Still Archived"})
    assert client.get(f"/learning-paths/{path['id']}").json()["status"] == "archived"


def test_course_backed_kind_cannot_change(client):
    course = client.post("/courses", json={"name": "Facade Course"}).json()
    path = [p for p in client.get("/learning-paths").json() if p["legacy_course_id"] == course["id"]][0]
    res = client.patch(f"/learning-paths/{path['id']}", json={"kind": "creative", "title": "Renamed"})
    assert res.status_code == 422
    kept = client.get(f"/learning-paths/{path['id']}").json()
    assert kept["kind"] == "academic_course"
    assert kept["title"] == "Facade Course"


def test_canvas_institution_uses_credential_base_url(db_session):
    user = _mk_user(db_session, "canvas-inst@test.dev")
    db_session.add(
        IntegrationCredential(
            user_id=user.id,
            provider="canvas",
            base_url="https://canvas.example.edu",
            token_encrypted="x",
        )
    )
    course = Course(
        user_id=user.id,
        name="Canvas Course",
        source_type="canvas",
        source_ref="123",
    )
    db_session.add(course)
    db_session.commit()
    db_session.refresh(course)
    path = ensure_path_for_course(db_session, course=course)
    db_session.commit()
    assert path.source_institution == "https://canvas.example.edu"


def test_null_required_path_fields_are_rejected(client):
    created = client.post("/learning-paths", json={"title": "Keep title"}).json()
    res = client.patch(f"/learning-paths/{created['id']}", json={"title": None})
    assert res.status_code == 422
    kept = client.get(f"/learning-paths/{created['id']}").json()
    assert kept["title"] == "Keep title"


def test_moving_resource_updates_learning_path(client, db_session):
    first = client.post("/courses", json={"name": "First course"}).json()
    second = client.post("/courses", json={"name": "Second course"}).json()
    resource = client.post(
        "/resources",
        json={"title": "Movable", "course_id": first["id"], "resource_type": "note"},
    ).json()
    moved = client.patch(f"/resources/{resource['id']}", json={"course_id": second["id"]})
    assert moved.status_code == 200
    paths = client.get("/learning-paths").json()
    second_path = [p for p in paths if p["legacy_course_id"] == second["id"]][0]
    row = db_session.get(Resource, UUID(resource["id"]))
    assert row is not None
    assert str(row.learning_path_id) == second_path["id"]


def test_new_course_resource_gets_learning_path(client, db_session):
    course = client.post("/courses", json={"name": "Assoc Course"}).json()
    created = client.post(
        "/resources",
        json={"title": "Lecture", "course_id": course["id"], "resource_type": "note"},
    )
    assert created.status_code == 200
    path = [p for p in client.get("/learning-paths").json() if p["legacy_course_id"] == course["id"]][0]
    row = db_session.get(Resource, UUID(created.json()["id"]))
    assert row is not None
    assert str(row.learning_path_id) == path["id"]


def test_canvas_collapse_keeps_children_moved_to_kept_course(db_session):
    from datetime import UTC, datetime, timedelta

    from app.services.canvas_sync import _collapse_duplicate_canvas_courses

    user = _mk_user(db_session, "collapse-keep@test.dev")
    older = datetime.now(UTC) - timedelta(days=1)
    keep = Course(
        user_id=user.id,
        name="Keep Canvas",
        source_type="canvas",
        source_ref="canvas-dup",
        created_at=older,
    )
    dup = Course(
        user_id=user.id,
        name="Dup Canvas",
        source_type="canvas",
        source_ref="canvas-dup",
    )
    db_session.add_all([keep, dup])
    db_session.commit()
    db_session.refresh(keep)
    db_session.refresh(dup)
    keep_path = ensure_path_for_course(db_session, course=keep)
    ensure_path_for_course(db_session, course=dup)
    resource = Resource(
        user_id=user.id,
        course_id=dup.id,
        title="Moved notes",
        resource_type="note",
    )
    notebook = Notebook(user_id=user.id, course_id=dup.id, title="Moved notebook")
    db_session.add_all([resource, notebook])
    db_session.commit()
    db_session.refresh(resource)
    db_session.refresh(notebook)

    removed = _collapse_duplicate_canvas_courses(db_session, user=user)
    db_session.commit()
    db_session.refresh(resource)
    db_session.refresh(notebook)
    db_session.refresh(keep_path)

    assert removed == 1
    assert resource.course_id == keep.id
    assert notebook.course_id == keep.id
    assert resource.learning_path_id == keep_path.id
    assert notebook.learning_path_id == keep_path.id


def test_canvas_collapse_merges_duplicate_study_flows(db_session):
    from datetime import UTC, datetime, timedelta

    from app.models.study_flow import StudyFlow, StudyFlowRun
    from app.services.canvas_sync import _collapse_duplicate_canvas_courses

    user = _mk_user(db_session, "collapse-flow@test.dev")
    older = datetime.now(UTC) - timedelta(days=1)
    keep = Course(
        user_id=user.id,
        name="Keep Canvas",
        source_type="canvas",
        source_ref="canvas-flow",
        created_at=older,
    )
    dup = Course(
        user_id=user.id,
        name="Dup Canvas",
        source_type="canvas",
        source_ref="canvas-flow",
    )
    db_session.add_all([keep, dup])
    db_session.commit()
    db_session.refresh(keep)
    db_session.refresh(dup)
    keep_flow = StudyFlow(user_id=user.id, course_id=keep.id, name="Keep flow", template_key="default_retrieval")
    dup_flow = StudyFlow(user_id=user.id, course_id=dup.id, name="Dup flow", template_key="default_retrieval")
    db_session.add_all([keep_flow, dup_flow])
    db_session.commit()
    db_session.refresh(keep_flow)
    db_session.refresh(dup_flow)
    run = StudyFlowRun(
        user_id=user.id,
        flow_id=dup_flow.id,
        current_step_key="read",
        status="in_progress",
        started_at=datetime.now(UTC),
    )
    db_session.add(run)
    db_session.commit()
    db_session.refresh(run)

    removed = _collapse_duplicate_canvas_courses(db_session, user=user)
    db_session.commit()
    db_session.refresh(run)
    db_session.refresh(keep_flow)

    assert removed == 1
    assert db_session.get(StudyFlow, dup_flow.id) is None
    assert keep_flow.course_id == keep.id
    assert run.flow_id == keep_flow.id


def test_canvas_collapse_keeps_one_active_study_run(db_session):
    from datetime import UTC, datetime, timedelta

    from app.models.study_flow import StudyFlow, StudyFlowRun
    from app.services.canvas_sync import _collapse_duplicate_canvas_courses

    user = _mk_user(db_session, "collapse-active-run@test.dev")
    older = datetime.now(UTC) - timedelta(days=1)
    keep = Course(
        user_id=user.id,
        name="Keep Canvas",
        source_type="canvas",
        source_ref="canvas-active",
        created_at=older,
    )
    dup = Course(user_id=user.id, name="Dup Canvas", source_type="canvas", source_ref="canvas-active")
    db_session.add_all([keep, dup])
    db_session.commit()
    db_session.refresh(keep)
    db_session.refresh(dup)
    keep_flow = StudyFlow(user_id=user.id, course_id=keep.id, name="Keep flow", template_key="default_retrieval")
    dup_flow = StudyFlow(user_id=user.id, course_id=dup.id, name="Dup flow", template_key="default_retrieval")
    db_session.add_all([keep_flow, dup_flow])
    db_session.commit()
    db_session.refresh(keep_flow)
    db_session.refresh(dup_flow)
    keep_run = StudyFlowRun(
        user_id=user.id,
        flow_id=keep_flow.id,
        current_step_key="read",
        status="in_progress",
        started_at=datetime.now(UTC),
    )
    dup_run = StudyFlowRun(
        user_id=user.id,
        flow_id=dup_flow.id,
        current_step_key="read",
        status="in_progress",
        started_at=datetime.now(UTC) - timedelta(minutes=5),
    )
    db_session.add_all([keep_run, dup_run])
    db_session.commit()

    _collapse_duplicate_canvas_courses(db_session, user=user)
    db_session.commit()
    db_session.refresh(keep_run)
    db_session.refresh(dup_run)
    active = (
        db_session.query(StudyFlowRun)
        .filter(StudyFlowRun.flow_id == keep_flow.id, StudyFlowRun.status == "in_progress")
        .all()
    )
    assert len(active) == 1
    assert active[0].id == keep_run.id
    assert dup_run.flow_id == keep_flow.id
    assert dup_run.status == "superseded"


def test_ensure_path_recovers_when_another_insert_wins(db_session, monkeypatch):
    user = _mk_user(db_session, "path-race@test.dev")
    course = Course(user_id=user.id, name="Race course", source_type="canvas", source_ref="race-1")
    db_session.add(course)
    db_session.commit()
    db_session.refresh(course)
    winner = LearningPath(
        user_id=user.id,
        title=course.name,
        kind="academic_course",
        status="active",
        source="canvas",
        legacy_course_id=course.id,
    )
    db_session.add(winner)
    db_session.commit()
    db_session.refresh(winner)

    real_execute = db_session.execute
    misses = {"left": 1}

    def execute_missing_once(statement, *args, **kwargs):
        result = real_execute(statement, *args, **kwargs)
        sql = str(statement)
        if misses["left"] and "legacy_course_id" in sql and "learning_paths" in sql:
            misses["left"] -= 1

            class _Empty:
                def scalars(self):
                    return self

                def first(self):
                    return None

            return _Empty()
        return result

    monkeypatch.setattr(db_session, "execute", execute_missing_once)
    path = ensure_path_for_course(db_session, course=course)
    db_session.commit()
    assert path.id == winner.id
    assert db_session.query(LearningPath).filter(LearningPath.legacy_course_id == course.id).count() == 1


def test_ensure_path_links_resources_left_unattached(db_session):
    user = _mk_user(db_session, "unlinked-canvas@test.dev")
    course = Course(user_id=user.id, name="Partial sync", source_type="canvas", source_ref="partial-1")
    db_session.add(course)
    db_session.commit()
    db_session.refresh(course)
    resource = Resource(
        user_id=user.id,
        course_id=course.id,
        title="Imported before failure",
        resource_type="file",
    )
    db_session.add(resource)
    db_session.commit()
    db_session.refresh(resource)
    assert resource.learning_path_id is None

    path = ensure_path_for_course(db_session, course=course)
    db_session.commit()
    db_session.refresh(resource)
    assert resource.learning_path_id == path.id
