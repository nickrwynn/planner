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
