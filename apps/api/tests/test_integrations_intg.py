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
    again = second.json()
    assert again["created_blocks"] + again["created_tasks"] == 0
    assert again["updated"] == 2
    assert len([b for b in client.get("/calendar/blocks").json() if b["title"] == "Homework 3"]) == 1
    assert len([t for t in client.get("/tasks").json() if t["title"] == "Midterm"]) == 1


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


def test_ics_unfolds_tzid_duration_and_same_feed_duplicates(client):
    client.patch("/calendar/state", json={"timezone": "America/Chicago"})
    folded = (
        "BEGIN:VCALENDAR\n"
        "BEGIN:VEVENT\n"
        "UID:fold-1\n"
        "SUMMARY:Very long Canvas title that continues\n"
        "  onto the next line\n"
        "DTSTART;TZID=America/Chicago:20260408T170000\n"
        "DURATION:PT1H\n"
        "END:VEVENT\n"
        "BEGIN:VEVENT\n"
        "UID:fold-1\n"
        "SUMMARY:Duplicate in same feed\n"
        "DTSTART;TZID=America/Chicago:20260408T170000\n"
        "DURATION:PT1H\n"
        "END:VEVENT\n"
        "BEGIN:VEVENT\n"
        "UID:all-day-due\n"
        "SUMMARY:Problem set\n"
        "DUE;VALUE=DATE:20260410\n"
        "END:VEVENT\n"
        "BEGIN:VEVENT\n"
        "UID:weekly-class\n"
        "SUMMARY:Seminar\n"
        "DTSTART;TZID=America/Chicago:20260408T090000\n"
        "DTEND;TZID=America/Chicago:20260408T100000\n"
        "RRULE:FREQ=WEEKLY;COUNT=3\n"
        "END:VEVENT\n"
        "END:VCALENDAR\n"
    )
    first = client.post("/integrations/calendar/ics", json={"ics_text": folded, "source": "canvas_ical"})
    assert first.status_code == 200
    body = first.json()
    assert body["created_blocks"] >= 4
    assert body["created_tasks"] == 1
    assert body["skipped_duplicates"] >= 1
    blocks = client.get("/calendar/blocks").json()
    titles = [b["title"] for b in blocks]
    assert any("Very long Canvas title that continues onto the next line" == title for title in titles)
    chicago_starts = [b["start_at"] for b in blocks if b["title"].startswith("Very long")]
    assert chicago_starts
    assert "22:00:00" in chicago_starts[0] or chicago_starts[0].endswith("22:00:00+00:00")
    tasks = client.get("/tasks").json()
    due = next(t["due_at"] for t in tasks if t["title"] == "Problem set")
    assert due.startswith("2026-04-11T04:59:00")
    assert titles.count("Seminar") == 3


def test_ics_date_only_assignment_and_cancelled_and_reimport(client):
    client.patch("/calendar/state", json={"timezone": "America/Chicago"})
    feed = (
        "BEGIN:VCALENDAR\n"
        "BEGIN:VEVENT\n"
        "UID:event-assignment-55\n"
        "SUMMARY:Homework 5\n"
        "DTSTART;VALUE=DATE:20260410\n"
        "DTEND;VALUE=DATE:20260411\n"
        "END:VEVENT\n"
        "BEGIN:VEVENT\n"
        "UID:cancelled-class\n"
        "SUMMARY:Cancelled lecture\n"
        "DTSTART:20260408T150000Z\n"
        "DTEND:20260408T160000Z\n"
        "STATUS:CANCELLED\n"
        "END:VEVENT\n"
        "BEGIN:VEVENT\n"
        "UID:bad-rule\n"
        "SUMMARY:Broken series\n"
        "DTSTART:20260408T170000Z\n"
        "DTEND:20260408T180000Z\n"
        "RRULE:FREQ=WEEKLY;COUNT=nope\n"
        "END:VEVENT\n"
        "END:VCALENDAR\n"
    )
    first = client.post("/integrations/calendar/ics", json={"ics_text": feed, "source": "canvas_ical"})
    assert first.status_code == 200
    tasks = client.get("/tasks").json()
    homework = next(t for t in tasks if t["title"] == "Homework 5")
    assert homework["due_at"].startswith("2026-04-11T04:59:00")
    blocks = client.get("/calendar/blocks").json()
    assert not any(b["title"] == "Cancelled lecture" for b in blocks)
    assert not any(b["title"] == "Homework 5" for b in blocks)
    changed = feed.replace("Homework 5", "Homework 5 revised").replace("20260410", "20260412").replace("20260411", "20260413")
    second = client.post("/integrations/calendar/ics", json={"ics_text": changed, "source": "canvas_ical"})
    assert second.status_code == 200
    tasks = client.get("/tasks").json()
    revised = next(t for t in tasks if t["title"] == "Homework 5 revised")
    assert revised["due_at"].startswith("2026-04-13T04:59:00")


def test_yearly_ics_recurrence_keeps_later_years(client):
    feed = (
        "BEGIN:VCALENDAR\n"
        "BEGIN:VEVENT\n"
        "UID:yearly-review\n"
        "SUMMARY:Annual review\n"
        "DTSTART;TZID=America/Chicago:20260408T090000\n"
        "DTEND;TZID=America/Chicago:20260408T100000\n"
        "RRULE:FREQ=YEARLY;COUNT=3\n"
        "END:VEVENT\n"
        "END:VCALENDAR\n"
    )
    res = client.post("/integrations/calendar/ics", json={"ics_text": feed, "source": "canvas_ical"})
    assert res.status_code == 200
    blocks = [b for b in client.get("/calendar/blocks").json() if b["title"] == "Annual review"]
    assert len(blocks) == 3
    years = sorted(b["start_at"][:4] for b in blocks)
    assert years == ["2026", "2027", "2028"]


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
