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
    assert body["feedback"]
    assert "Rubric score uses" not in body["feedback"]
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


def test_copied_summary_is_penalized(client):
    source = "Linear independence means no vector is a combination of the others."
    copied = client.post("/study-flows/score", json={"source_text": source, "student_text": source}).json()
    paraphrased = client.post(
        "/study-flows/score",
        json={
            "source_text": source,
            "student_text": "Independence means each vector adds a direction that the others cannot produce, because none is a combination of the rest.",
        },
    ).json()
    assert copied["verbatim_penalty"] > 0
    assert copied["score"] < 0.95
    assert copied["score"] < paraphrased["score"]
    assert "own words" in copied["feedback"].lower()
    assert paraphrased["verbatim_penalty"] == 0


def test_close_restatement_is_not_capped_as_a_copy(client):
    source = "Linear independence means no vector is a combination of the others."
    restatement = client.post(
        "/study-flows/score",
        json={
            "source_text": source,
            "student_text": "Linear independence means no vector is a combination of the other vectors.",
        },
    ).json()
    copied = client.post("/study-flows/score", json={"source_text": source, "student_text": source}).json()
    assert restatement["verbatim_penalty"] > 0
    assert restatement["score"] > 0.45
    assert copied["score"] <= 0.45
    assert restatement["score"] > copied["score"]


def test_short_source_explanation_is_not_capped_as_a_copy(client):
    explained = client.post(
        "/study-flows/score",
        json={
            "source_text": "Light absorption",
            "student_text": (
                "Light absorption matters because chlorophyll captures light and the plant "
                "then makes glucose from carbon dioxide and water."
            ),
        },
    ).json()
    embedded = client.post(
        "/study-flows/score",
        json={
            "source_text": "the cell",
            "student_text": "Photosynthesis stores energy in the cellular structures of the leaf.",
        },
    ).json()
    assert explained["score"] > 0.45
    assert embedded["verbatim_penalty"] == 0


def test_relationship_markers_need_source_overlap(client):
    res = client.post(
        "/study-flows/score",
        json={
            "source_text": "Linear independence means no vector is a combination of the others.",
            "student_text": "Because therefore the weather is pleasant today and unrelated.",
        },
    ).json()
    assert res["score"] < 0.5


def test_empty_source_scores_zero(client):
    res = client.post("/study-flows/score", json={"source_text": "a an", "student_text": "A clear explanation of the idea."})
    assert res.json()["score"] == 0


def test_prerequisite_matching_accepts_plural_and_failed_item(client):
    ready = client.post(
        "/learning/prerequisites",
        json={"topic": "linear independence", "known": ["linear combinations"]},
    )
    assert ready.json()["ready"] is True
    photo = client.post(
        "/learning/prerequisites",
        json={"topic": "plant biology", "known": ["cells"], "failed_item": "photosynthesis"},
    )
    assert "chlorophyll" in photo.json()["missing_prerequisites"]


def test_infinite_numeric_answers_match(client):
    ok = client.post("/learning/math-check", json={"left": "inf", "right": "inf"})
    assert ok.json()["ok"] is True
    bad = client.post("/learning/math-check", json={"left": "inf", "right": "-inf"})
    assert bad.json()["ok"] is False


def test_equivalent_fractions_match_decimals(client):
    ok = client.post("/learning/math-check", json={"left": "1/2", "right": "0.5"})
    assert ok.json()["ok"] is True
    same = client.post("/learning/math-check", json={"left": "2/4", "right": "1/2"})
    assert same.json()["ok"] is True
    bad = client.post("/learning/math-check", json={"left": "1/0", "right": "1"})
    assert bad.json()["ok"] is False
    symbolic = client.post("/learning/math-check", json={"left": "x/2", "right": "0.5"})
    assert symbolic.json()["ok"] is False


def test_definitional_absolutes_are_not_automatic_misconceptions(client):
    res = client.post(
        "/study-flows/score",
        json={
            "source_text": "A square is a rectangle with four equal sides.",
            "student_text": "A square is only a rectangle when all four sides are equal.",
        },
    ).json()
    assert "always or never" not in res["feedback"].lower()


def test_prerequisite_matching_rejects_partial_and_embedded_phrases(client):
    partial = client.post(
        "/learning/prerequisites",
        json={"topic": "linear independence", "known": ["linear"]},
    )
    assert partial.json()["ready"] is False
    embedded = client.post(
        "/learning/prerequisites",
        json={"topic": "linear independence", "known": ["nonlinear combination"]},
    )
    assert embedded.json()["ready"] is False
    topic = client.post(
        "/learning/prerequisites",
        json={"topic": "nonlinear independence", "known": ["vectors"]},
    )
    assert topic.json()["missing_prerequisites"] == []


def test_summary_without_relationships_gets_connection_feedback(client):
    res = client.post(
        "/study-flows/score",
        json={
            "source_text": "Linear independence means no vector is a combination of the others.",
            "student_text": "A group stays independent when each vector adds a direction the others cannot already make.",
        },
    ).json()
    assert res["coverage"] >= 0.35
    assert "connect" in res["feedback"].lower()


def test_padded_copy_still_gets_verbatim_penalty(client):
    source = "Linear independence means no vector is a combination of the others."
    padded = client.post(
        "/study-flows/score",
        json={"source_text": source, "student_text": source + " Extra words here."},
    ).json()
    assert padded["verbatim_penalty"] > 0
    assert "own words" in padded["feedback"].lower()
    stuffed = client.post(
        "/study-flows/score",
        json={
            "source_text": source,
            "student_text": source + " " + " ".join(f"paddingtoken{i}" for i in range(20)),
        },
    ).json()
    assert stuffed["coverage"] >= 0.85
    assert stuffed["verbatim_penalty"] > 0
    assert stuffed["score"] <= 0.45
    assert "own words" in stuffed["feedback"].lower()
    repeated = "Cells cells cells divide divide divide after after after growth growth growth."
    repeated_pad = client.post(
        "/study-flows/score",
        json={
            "source_text": repeated,
            "student_text": repeated + " " + " ".join(f"paddingtoken{i}" for i in range(20)),
        },
    ).json()
    assert repeated_pad["verbatim_penalty"] > 0
    assert repeated_pad["score"] <= 0.45
    short_words = "Ions move and cells grow after light."
    short_pad = client.post(
        "/study-flows/score",
        json={
            "source_text": short_words,
            "student_text": short_words + " " + " ".join(f"paddingtoken{i}" for i in range(12)),
        },
    ).json()
    assert short_pad["verbatim_penalty"] > 0
    assert short_pad["score"] <= 0.45


def test_no_fixed_learning_styles(client):
    body = client.get("/learning/knowledge-types").json()
    assert body["learning_styles"] is None
    assert "motor" in body["knowledge_types"]
    assert "independent" in body["assistance_levels"]
