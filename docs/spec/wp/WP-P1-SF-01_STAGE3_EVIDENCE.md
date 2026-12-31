# WP-P1-SF-01 Stage 3 evidence

**Branch:** `cursor/wp-p1-sf-01-e16f`  
**Environment:** local API tests, Python 3.12, SQLite; web typecheck

## Commands and results

| Command | Result |
| --- | --- |
| `python3 -m pytest -q` from `apps/api` | **329 passed** |
| `pnpm --filter @planner/web typecheck` | success |

Unexecuted: GitHub Actions on this SHA. Do not treat those as passed.

## Requirement evidence

| ID | Evidence |
| --- | --- |
| SF-STG-001 | `test_six_stages_are_ordered` |
| SF-STG-002 | stages API is the user-facing lifecycle; engines are not exposed as alternate sequences |
| SF-REG-001 | `test_quiz_supports_multiple_stages` |
| SF-REG-002 | templates and methods served from API after registry seed |
| SF-BLD-006 | `test_default_templates_cover_subject_families` |
| SF-EV-001 | `test_learning_event_records_assistance_and_duration`, `test_learning_events_are_owned`, `test_learning_event_rejects_foreign_references_and_forged_provenance` |
