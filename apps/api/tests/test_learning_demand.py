from __future__ import annotations


def test_learning_demand_is_read_only(client):
    client.post("/tasks", json={"title": "Exam review", "task_type": "exam", "estimated_minutes": 90})
    before = client.get("/calendar/blocks").json()
    demand = client.get("/learning/demand")
    assert demand.status_code == 200
    body = demand.json()
    assert body["calendar_writes_mastery"] is False
    assert body["user_must_approve_calendar_changes"] is True
    assert any(item["title"] == "Exam review" for item in body["items"])
    after = client.get("/calendar/blocks").json()
    assert after == before


def test_learning_demand_skips_non_work_planner_items(client):
    client.post(
        "/tasks",
        json={"title": "Lecture", "estimated_minutes": 75, "logistics_json": {"kind": "event"}},
    )
    client.post(
        "/tasks",
        json={"title": "Scratch note", "logistics_json": {"kind": "note"}},
    )
    client.post(
        "/tasks",
        json={"title": "Today focus", "logistics_json": {"kind": "focus"}},
    )
    client.post("/tasks", json={"title": "Problem set", "estimated_minutes": 50, "task_type": "assignment"})
    body = client.get("/learning/demand").json()
    titles = {item["title"] for item in body["items"]}
    assert "Problem set" in titles
    assert "Lecture" not in titles
    assert "Scratch note" not in titles
    assert "Today focus" not in titles


def _start_studyflow_run(client, db_session, course_id: str, *, excerpts: list[dict] | None = None) -> dict:
    from uuid import UUID
    from app.models.study_flow import StudyFlowRun

    flow = client.get(f"/study-flows/by-course/{course_id}").json()
    run = db_session.get(StudyFlowRun, UUID(flow["active_run"]["id"]))
    run.progress_json = {
        "active_excerpt_id": (excerpts or [{"id": "ex-1"}])[0]["id"],
        "excerpts": excerpts
        or [
            {
                "id": "ex-1",
                "cursor_step_index": 0,
                "steps": [{"id": "s1", "action": "read_aloud", "status": "active"}],
            }
        ],
    }
    db_session.add(run)
    db_session.commit()
    return flow


def test_untouched_studyflow_run_is_not_demand(client):
    course = client.post("/courses", json={"name": "Physics"}).json()
    client.get(f"/study-flows/by-course/{course['id']}")
    body = client.get("/learning/demand").json()
    assert [item["kind"] for item in body["items"]].count("studyflow_run") == 0


def test_studyflow_run_stage_matches_declared_stages(client, db_session):
    course = client.post("/courses", json={"name": "Physics"}).json()
    flow = _start_studyflow_run(client, db_session, course["id"])
    body = client.get("/learning/demand").json()
    run_items = [item for item in body["items"] if item["kind"] == "studyflow_run"]
    assert run_items
    assert run_items[0]["run_id"] == flow["active_run"]["id"]
    assert run_items[0]["step_key"] == "read"
    assert run_items[0]["stage"] in body["stages"]
    assert run_items[0]["stage"] == "acquisition"


def test_studyflow_calendar_task_is_not_counted_twice(client, db_session):
    course = client.post("/courses", json={"name": "Chemistry"}).json()
    _start_studyflow_run(client, db_session, course["id"])
    client.post(
        "/tasks",
        json={
            "title": "StudyFlow: bonding",
            "task_type": "reading",
            "estimated_minutes": 45,
            "logistics_json": {"kind": "studyflow", "course_id": course["id"], "studyflow": True},
        },
    )
    body = client.get("/learning/demand").json()
    kinds = [item["kind"] for item in body["items"]]
    assert kinds.count("studyflow_run") == 0
    assert any(item["title"] == "StudyFlow: bonding" for item in body["items"])


def test_studyflow_flag_suppresses_matching_run(client, db_session):
    course = client.post("/courses", json={"name": "Biology"}).json()
    _start_studyflow_run(client, db_session, course["id"])
    client.post(
        "/tasks",
        json={
            "title": "StudyFlow flag only",
            "task_type": "reading",
            "estimated_minutes": 45,
            "logistics_json": {"kind": "reading", "course_id": course["id"], "studyflow": True},
        },
    )
    body = client.get("/learning/demand").json()
    assert [item["kind"] for item in body["items"]].count("studyflow_run") == 0


def test_studyflow_stage_follows_live_excerpt_progress(client, db_session):
    from uuid import UUID
    from app.models.study_flow import StudyFlowRun

    course = client.post("/courses", json={"name": "History"}).json()
    flow = client.get(f"/study-flows/by-course/{course['id']}").json()
    run = db_session.get(StudyFlowRun, UUID(flow["active_run"]["id"]))
    run.progress_json = {
        "active_excerpt_id": "ex-1",
        "excerpts": [
            {
                "id": "ex-1",
                "cursor_step_index": 0,
                "steps": [{"id": "s1", "action": "summarize", "status": "active"}],
            }
        ],
    }
    db_session.add(run)
    db_session.commit()
    body = client.get("/learning/demand").json()
    run_items = [item for item in body["items"] if item["kind"] == "studyflow_run"]
    assert run_items
    assert run_items[0]["step_key"] == "summarize"
    assert run_items[0]["stage"] == "consolidation"


def test_completed_excerpt_uses_next_unfinished_step(client, db_session):
    from uuid import UUID
    from app.models.study_flow import StudyFlowRun

    course = client.post("/courses", json={"name": "History"}).json()
    flow = client.get(f"/study-flows/by-course/{course['id']}").json()
    run = db_session.get(StudyFlowRun, UUID(flow["active_run"]["id"]))
    run.progress_json = {
        "active_excerpt_id": "ex-1",
        "excerpts": [
            {
                "id": "ex-1",
                "cursor_step_index": 1,
                "steps": [{"id": "s1", "action": "quiz", "status": "done"}],
            },
            {
                "id": "ex-2",
                "cursor_step_index": 0,
                "steps": [{"id": "s2", "action": "read_aloud", "status": "active"}],
            },
        ],
    }
    db_session.add(run)
    db_session.commit()
    body = client.get("/learning/demand").json()
    run_items = [item for item in body["items"] if item["kind"] == "studyflow_run"]
    assert run_items
    assert run_items[0]["step_key"] == "read"
    assert run_items[0]["stage"] == "acquisition"

    run.progress_json = {
        "active_excerpt_id": "ex-1",
        "excerpts": [
            {
                "id": "ex-1",
                "cursor_step_index": 1,
                "steps": [{"id": "s1", "action": "quiz", "status": "done"}],
            }
        ],
    }
    db_session.add(run)
    db_session.commit()
    body = client.get("/learning/demand").json()
    assert [item["kind"] for item in body["items"]].count("studyflow_run") == 0


def test_sample_problem_maps_to_application(client, db_session):
    course = client.post("/courses", json={"name": "Algebra"}).json()
    _start_studyflow_run(
        client,
        db_session,
        course["id"],
        excerpts=[
            {
                "id": "ex-1",
                "cursor_step_index": 0,
                "steps": [{"id": "s1", "action": "sample_problem", "status": "active"}],
            }
        ],
    )
    body = client.get("/learning/demand").json()
    run_items = [item for item in body["items"] if item["kind"] == "studyflow_run"]
    assert run_items
    assert run_items[0]["step_key"] == "sample_problem"
    assert run_items[0]["stage"] == "application"


def test_newest_unfinished_excerpt_is_not_skipped(client, db_session):
    course = client.post("/courses", json={"name": "History"}).json()
    _start_studyflow_run(
        client,
        db_session,
        course["id"],
        excerpts=[
            {
                "id": "ex-new",
                "cursor_step_index": 0,
                "steps": [{"id": "s-new", "action": "read_aloud", "status": "active"}],
            },
            {
                "id": "ex-old",
                "cursor_step_index": 1,
                "steps": [{"id": "s-old", "action": "quiz", "status": "done"}],
            },
        ],
    )
    from uuid import UUID
    from app.models.study_flow import StudyFlowRun

    flow = client.get(f"/study-flows/by-course/{course['id']}").json()
    run = db_session.get(StudyFlowRun, UUID(flow["active_run"]["id"]))
    progress = dict(run.progress_json or {})
    progress["active_excerpt_id"] = "ex-old"
    run.progress_json = progress
    db_session.add(run)
    db_session.commit()
    body = client.get("/learning/demand").json()
    run_items = [item for item in body["items"] if item["kind"] == "studyflow_run"]
    assert run_items
    assert run_items[0]["step_key"] == "read"


def test_cursor_on_completed_step_uses_unfinished_step(client, db_session):
    course = client.post("/courses", json={"name": "History"}).json()
    _start_studyflow_run(
        client,
        db_session,
        course["id"],
        excerpts=[
            {
                "id": "ex-1",
                "cursor_step_index": 0,
                "steps": [
                    {"id": "s1", "action": "comment", "status": "done"},
                    {"id": "s2", "action": "sample_problem", "status": "active"},
                ],
            }
        ],
    )
    body = client.get("/learning/demand").json()
    run_items = [item for item in body["items"] if item["kind"] == "studyflow_run"]
    assert run_items
    assert run_items[0]["step_key"] == "sample_problem"
    assert run_items[0]["stage"] == "application"


def test_excerpt_task_does_not_hide_other_excerpts(client, db_session):
    course = client.post("/courses", json={"name": "Chemistry"}).json()
    _start_studyflow_run(
        client,
        db_session,
        course["id"],
        excerpts=[
            {
                "id": "ex-1",
                "cursor_step_index": 0,
                "steps": [{"id": "s1", "action": "read_aloud", "status": "active"}],
            },
            {
                "id": "ex-2",
                "cursor_step_index": 0,
                "steps": [{"id": "s2", "action": "summarize", "status": "active"}],
            },
        ],
    )
    client.post(
        "/tasks",
        json={
            "title": "StudyFlow excerpt 1",
            "task_type": "reading",
            "estimated_minutes": 45,
            "logistics_json": {
                "kind": "studyflow",
                "course_id": course["id"],
                "studyflow": True,
                "excerpt_id": "ex-1",
            },
        },
    )
    body = client.get("/learning/demand").json()
    assert any(item["kind"] == "studyflow_run" for item in body["items"])
    assert any(item["title"] == "StudyFlow excerpt 1" for item in body["items"])
