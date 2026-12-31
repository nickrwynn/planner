from __future__ import annotations

from datetime import datetime, timedelta, timezone


def test_from_learning_creates_drafts_only(client):
    client.post("/tasks", json={"title": "Lab writeup", "estimated_minutes": 60, "task_type": "assignment"})
    start = datetime(2026, 4, 6, 12, 0, tzinfo=timezone.utc)
    end = start + timedelta(days=2)
    res = client.post(
        "/calendar/from-learning",
        json={"horizon_start": start.isoformat(), "horizon_end": end.isoformat(), "scope": "week"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["calendar_writes_mastery"] is False
    assert body["user_must_approve_calendar_changes"] is True
    assert body["count"] >= 1
    blocks = client.get("/calendar/blocks").json()
    assert not any(b["kind"] == "work_session" for b in blocks)
    pid = body["alternatives"][0]["id"]
    assert client.post(f"/calendar/proposals/{pid}/reject").status_code == 200
    blocks = client.get("/calendar/blocks").json()
    assert not any(b["kind"] == "work_session" for b in blocks)
