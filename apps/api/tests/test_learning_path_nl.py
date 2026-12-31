from __future__ import annotations

FPGA = (
    "I want to learn FPGA development. I already know C++ and computer architecture, "
    "but I have limited digital logic experience. I can dedicate six hours per week."
)
# The spec example uses words, so also cover a numeric hours form.
FPGA_NUMERIC = (
    "I want to learn FPGA development. I already know C++ and computer architecture, "
    "but I have limited digital logic experience. I can dedicate 6 hours per week."
)


def test_nl_draft_parses_fpga_example_without_saving(client):
    before = client.get("/learning-paths").json()
    res = client.post("/learning-paths/draft-from-nl", json={"message": FPGA_NUMERIC})
    assert res.status_code == 200
    draft = res.json()
    assert "FPGA" in draft["title"] or "Fpga" in draft["title"] or "fpga" in draft["title"].lower()
    assert draft["saved"] is False
    assert draft["weekly_minutes_budget"] == 360
    assert draft["prior_knowledge"]
    assert any("digital logic" in p.lower() for p in draft["prerequisites"])
    assert any("not enroll" in a.lower() or "purchase" in a.lower() for a in draft["assumptions"])
    after = client.get("/learning-paths").json()
    assert len(after) == len(before)


def test_nl_save_after_edit_creates_path_without_course(client):
    draft = client.post("/learning-paths/draft-from-nl", json={"message": FPGA_NUMERIC}).json()
    courses_before = client.get("/courses").json()
    saved = client.post(
        "/learning-paths",
        json={
            "title": draft["title"],
            "description": draft["description"],
            "kind": draft["kind"],
            "objectives": draft["objectives"],
            "prior_knowledge": draft["prior_knowledge"],
            "prerequisites": draft["prerequisites"],
            "curriculum": draft["curriculum"],
            "weekly_minutes_budget": draft["weekly_minutes_budget"],
        },
    )
    assert saved.status_code == 200
    body = saved.json()
    assert body["legacy_course_id"] is None
    assert body["weekly_minutes_budget"] == 360
    assert len(client.get("/courses").json()) == len(courses_before)


def test_nl_parser_accepts_spec_wording_hours_phrase(client):
    # Keep the frozen spec sentence as a fixture even if hours are spelled out.
    res = client.post("/learning-paths/draft-from-nl", json={"message": FPGA})
    assert res.status_code == 200
    body = res.json()
    assert body["saved"] is False
    assert body["weekly_minutes_budget"] == 360
