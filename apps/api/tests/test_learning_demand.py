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
