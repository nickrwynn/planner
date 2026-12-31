from __future__ import annotations


def _general_template(client):
    templates = client.get("/study-templates").json()
    return [t for t in templates if t["subject_family"] == "general"][0]


def test_save_creates_new_version_and_allows_duplicate_methods(client):
    general = _general_template(client)
    detail = client.get(f"/study-templates/{general['id']}").json()
    stages = []
    for stage in detail["stages"]:
        methods = list(stage["methods"])
        if stage["key"] == "consolidation":
            methods.append({"method_id": "quiz", "method_version": 1, "enabled": True})
        stages.append({"key": stage["key"], "methods": methods})
    saved = client.put(f"/study-templates/{general['id']}", json={"name": "My general", "stages": stages})
    assert saved.status_code == 200
    body = saved.json()
    assert body["version"] >= 1
    consolidation = [s for s in body["stages"] if s["key"] == "consolidation"][0]
    assert sum(1 for m in consolidation["methods"] if m["method_id"] == "quiz") >= 2


def test_skip_stage_is_not_completed(client):
    general = _general_template(client)
    started = client.post("/study-executions", json={"template_id": general["id"], "control_mode": "manual"})
    assert started.status_code == 200
    run_id = started.json()["id"]
    skipped = client.post(f"/study-executions/{run_id}/skip-stage", json={"stage_key": "orientation"})
    assert skipped.status_code == 200
    assert skipped.json()["stage_states"]["orientation"] == "skipped"
    assert skipped.json()["stage_states"]["orientation"] != "completed"
    second = client.post(f"/study-executions/{run_id}/skip-stage", json={"stage_key": "acquisition"})
    assert second.status_code == 200
    assert second.json()["stage_states"]["orientation"] == "skipped"
    assert second.json()["stage_states"]["acquisition"] == "skipped"


def test_default_gate_failure_is_targeted_remediation(client):
    res = client.post("/study-gates/failure")
    assert res.status_code == 200
    assert res.json()["policy"] == "targeted_remediation"


def test_legacy_import_preserves_custom_steps(client):
    imported = client.post(
        "/study-templates/import-legacy",
        json={
            "name": "Legacy import",
            "steps": [
                {"action": "comment"},
                {"action": "quiz", "gate": True, "on_fail": "restart_sequence"},
            ],
        },
    )
    assert imported.status_code == 200
    methods = [m["method_id"] for stage in imported.json()["stages"] for m in stage["methods"]]
    assert "ask" in methods
    assert "quiz" in methods


def test_legacy_import_keeps_unmapped_custom_steps(client):
    imported = client.post(
        "/study-templates/import-legacy",
        json={
            "name": "Custom legacy",
            "steps": [
                {"action": "comment"},
                {"action": "draw_diagram", "gate": True, "on_fail": "retry_step"},
            ],
        },
    )
    assert imported.status_code == 200
    methods = [m for stage in imported.json()["stages"] for m in stage["methods"]]
    custom = [m for m in methods if m["method_id"] == "draw_diagram"]
    assert custom
    assert custom[0]["config"]["legacy_action"] == "draw_diagram"
    assert custom[0]["config"]["gate"] is True


def test_invalid_stage_save_is_rejected(client):
    general = _general_template(client)
    detail = client.get(f"/study-templates/{general['id']}").json()
    stages = [{"key": stage["key"], "methods": stage["methods"]} for stage in detail["stages"]]
    stages.append({"key": "not_a_stage", "methods": []})
    res = client.put(f"/study-templates/{general['id']}", json={"name": "Bad", "stages": stages})
    assert res.status_code == 422


def test_skip_unknown_stage_is_rejected_and_current_stage_advances(client):
    general = _general_template(client)
    started = client.post("/study-executions", json={"template_id": general["id"]}).json()
    bad = client.post(f"/study-executions/{started['id']}/skip-stage", json={"stage_key": "nope"})
    assert bad.status_code == 422
    skipped = client.post(f"/study-executions/{started['id']}/skip-stage", json={"stage_key": "orientation"})
    assert skipped.status_code == 200
    assert skipped.json()["current_stage_key"] == "acquisition"


def test_execution_rejects_foreign_learning_path(client, db_session):
    from app.models.user import User

    owner = User(email="exec-owner@test.dev", name="owner")
    other = User(email="exec-other@test.dev", name="other")
    db_session.add_all([owner, other])
    db_session.commit()
    db_session.refresh(owner)
    db_session.refresh(other)
    path = client.post(
        "/learning-paths",
        json={"title": "Owner path"},
        headers={"X-User-Id": str(owner.id)},
    ).json()
    general = _general_template(client)
    res = client.post(
        "/study-executions",
        json={"template_id": general["id"], "learning_path_id": path["id"]},
        headers={"X-User-Id": str(other.id)},
    )
    assert res.status_code == 404


def test_saving_default_twice_reuses_user_template(client):
    general = _general_template(client)
    detail = client.get(f"/study-templates/{general['id']}").json()
    stages = [{"key": stage["key"], "methods": stage["methods"]} for stage in detail["stages"]]
    first = client.put(f"/study-templates/{general['id']}", json={"name": "Mine", "stages": stages}).json()
    second = client.put(f"/study-templates/{general['id']}", json={"name": "Mine again", "stages": stages}).json()
    assert first["id"] == second["id"]
    assert second["version"] == first["version"] + 1
    listed = [t for t in client.get("/study-templates").json() if t["subject_family"] == "general" and t["user_id"]]
    assert len(listed) == 1
    assert listed[0]["source_template_id"] == general["id"]


def test_saving_default_does_not_overwrite_legacy_import(client):
    imported = client.post(
        "/study-templates/import-legacy",
        json={"name": "Legacy import", "steps": [{"action": "comment"}, {"action": "quiz"}]},
    ).json()
    general = [
        t
        for t in client.get("/study-templates").json()
        if t["subject_family"] == "general" and t["is_default"]
    ][0]
    detail = client.get(f"/study-templates/{general['id']}").json()
    stages = [{"key": stage["key"], "methods": stage["methods"]} for stage in detail["stages"]]
    saved = client.put(f"/study-templates/{general['id']}", json={"name": "My general", "stages": stages}).json()
    assert saved["id"] != imported["id"]
    kept = client.get(f"/study-templates/{imported['id']}").json()
    assert kept["name"] == "Legacy import"
    methods = [m["method_id"] for stage in kept["stages"] for m in stage["methods"]]
    assert "ask" in methods
    assert "quiz" in methods


def test_skipping_last_stage_completes_execution(client):
    general = _general_template(client)
    started = client.post("/study-executions", json={"template_id": general["id"]}).json()
    last = None
    for stage in (
        "orientation",
        "acquisition",
        "comprehension",
        "application",
        "consolidation",
        "retention_transfer",
    ):
        last = client.post(f"/study-executions/{started['id']}/skip-stage", json={"stage_key": stage})
        assert last.status_code == 200
        assert last.json()["stage_states"][stage] == "skipped"
    assert last is not None
    assert last.json()["status"] == "completed"
    assert last.json()["completed_at"]


def test_nl_template_proposal_is_not_saved(client):
    before = client.get("/study-templates").json()
    proposed = client.post(
        "/study-templates/propose",
        json={"message": "I want intuition first, then a visual example, then test myself."},
    )
    assert proposed.status_code == 200
    assert proposed.json()["saved"] is False
    assert proposed.json()["requires_approval"] is True
    after = client.get("/study-templates").json()
    assert len(after) == len(before)
