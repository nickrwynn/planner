# WP-P1-LP-02 Stage 3 evidence

**Branch:** `cursor/wp-p1-lp-02-e16f`  
**Environment:** local API tests, Python 3.12, SQLite; web typecheck

## Commands and results

| Command | Result |
| --- | --- |
| `python3 -m pytest -q` from `apps/api` | **323 passed** |
| `pnpm --filter @planner/web typecheck` | success |

Unexecuted: GitHub Actions on this SHA. Do not treat those as passed.

## Requirement evidence

| ID | Evidence |
| --- | --- |
| SF-LP-005 | `test_nl_draft_parses_fpga_example_without_saving`, `test_nl_parser_accepts_spec_wording_hours_phrase`, `test_nl_save_after_edit_creates_path_without_course`, `test_nl_parser_keeps_abbreviations_and_safe_kinds`, `test_nl_enrichment_falls_back_on_non_object_json`, `test_nl_enrichment_copies_effort_and_finalizes_usage`, `test_nl_enrichment_rejects_nonfinite_and_out_of_range_numbers`, `test_nl_draft_falls_back_when_ai_cap_is_reached` |
| SF-LP-006 | draft/save does not create a course; assumptions state no enrollment or purchase |
