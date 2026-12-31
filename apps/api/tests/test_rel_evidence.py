from __future__ import annotations

from pathlib import Path


def _repo_root() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "docs" / "spec" / "wp" / "WP-P0-REL-01_STAGE3_EVIDENCE.md").is_file():
            return parent
    raise AssertionError("repository root not found")


def test_rel_evidence_keeps_gates_open_and_production_no_go():
    text = (_repo_root() / "docs" / "spec" / "wp" / "WP-P0-REL-01_STAGE3_EVIDENCE.md").read_text(encoding="utf-8")
    assert "Gate 0A:** OPEN" in text
    assert "Gate 0B:** OPEN" in text
    assert "Gate 0C:** OPEN" in text
    assert "Production:** NO_GO" in text
    assert "M0 / Phase 0:** OPEN" in text
    assert "M0 complete" not in text.lower()
