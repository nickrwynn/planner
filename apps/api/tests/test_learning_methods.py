from __future__ import annotations


def test_rubric_replaces_token_overlap_feedback(client):
    res = client.post(
        "/study-flows/score",
        json={
            "source_text": "Linear independence means no vector is a combination of the others.",
            "student_text": "Independence means a vector is not a combination of the others because the coefficients vanish.",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert "Rubric score" in body["feedback"]
    assert body["score"] > 0


def test_prerequisite_branch_for_linear_independence(client):
    res = client.post(
        "/learning/prerequisites",
        json={"topic": "linear independence", "known": ["vectors"], "failed_item": "linear independence"},
    )
    assert res.status_code == 200
    assert "linear combination" in res.json()["missing_prerequisites"]
    ready = client.post(
        "/learning/prerequisites",
        json={"topic": "linear independence", "known": ["linear combination"]},
    )
    assert ready.json()["ready"] is True


def test_confusion_switches_representation(client):
    res = client.post("/learning/confusion", json={"representation": "formal", "note": "too abstract"})
    assert res.status_code == 200
    assert res.json()["next_representation"] != "formal"


def test_math_check_is_numeric_only(client):
    ok = client.post("/learning/math-check", json={"left": "2.0", "right": "2"})
    assert ok.json()["ok"] is True
    bad = client.post("/learning/math-check", json={"left": "x+1", "right": "1+x"})
    assert bad.json()["ok"] is False
    assert bad.json()["scope"] == "numeric equality only"


def test_tic_stops_at_first_independent_success(client):
    res = client.post(
        "/learning/tic",
        json={
            "samples": [
                {"active_ms": 1000, "independent_success": False},
                {"active_ms": 2500, "independent_success": True},
                {"active_ms": 9000, "independent_success": True},
            ]
        },
    )
    assert res.json()["tic_ms"] == 3500


def test_no_fixed_learning_styles(client):
    body = client.get("/learning/knowledge-types").json()
    assert body["learning_styles"] is None
    assert "motor" in body["knowledge_types"]
    assert "independent" in body["assistance_levels"]
