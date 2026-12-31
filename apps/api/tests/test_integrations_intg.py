from __future__ import annotations

ICS = """BEGIN:VCALENDAR
BEGIN:VEVENT
UID:canvas-1
SUMMARY:Homework 3
DTSTART:20260408T170000Z
DTEND:20260408T180000Z
END:VEVENT
BEGIN:VEVENT
UID:canvas-2
SUMMARY:Midterm
DUE:20260410T170000Z
END:VEVENT
END:VCALENDAR
"""


def test_ics_import_and_duplicate_prevention(client):
    first = client.post("/integrations/calendar/ics", json={"ics_text": ICS, "source": "canvas_ical"})
    assert first.status_code == 200
    body = first.json()
    assert body["created_blocks"] + body["created_tasks"] == 2
    assert body["external_writes"] is False
    second = client.post("/integrations/calendar/ics", json={"ics_text": ICS, "source": "canvas_ical"})
    assert second.json()["skipped_duplicates"] == 2


def test_ics_fetch_rejects_non_allowlisted_url(client):
    res = client.post(
        "/integrations/calendar/ics",
        json={"feed_url": "https://evil.example/calendar.ics"},
    )
    assert res.status_code == 400


def test_syllabus_extract_is_draft_until_approve(client):
    draft = client.post(
        "/learning/syllabus/extract",
        json={"text": "Midterm exam 2026-04-10\nHomework 20%\nFinal 40%"},
    ).json()
    assert draft["authoritative"] is False
    assert draft["status"] == "draft"
    denied = client.post("/learning/syllabus/approve", json={"draft": draft, "approved": False}).json()
    assert denied["authoritative"] is False
    approved = client.post("/learning/syllabus/approve", json={"draft": draft, "approved": True}).json()
    assert approved["authoritative"] is True


def test_grade_forecast_requires_actual_scores(client):
    missing = client.post("/courses/grade-forecast", json={"scores": []}).json()
    assert missing["available"] is False
    assert missing["completion_is_not_grade"] is True
    ok = client.post(
        "/courses/grade-forecast",
        json={"scores": [{"score": 90, "weight": 20}, {"score": 80, "weight": 30}], "target_pct": 85},
    ).json()
    assert ok["available"] is True
    assert ok["guaranteed_outcome"] is False
