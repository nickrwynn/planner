# WP-P1-LP-01 Stage 3 evidence

**Branch:** `cursor/wp-p1-lp-01-e16f` (stacked on WP-P0-AI-01 until that package merges)  
**Environment:** local API tests, Python 3.12, SQLite

## Commands and results

| Command | Result |
| --- | --- |
| `python3 -m pytest -q` from `apps/api` | **170 passed** |
| `pnpm lint` | success (existing hook warnings only) |
| `pnpm --filter @planner/web typecheck` | success |

Unexecuted: GitHub Actions on this SHA; production migration. Do not treat those as passed.

## Requirement evidence

| ID | Evidence |
| --- | --- |
| SF-LP-001 / SF-PRD-001 | `test_create_nonacademic_path_without_course` |
| SF-LP-002 | `test_manual_course_creates_academic_path` |
| SF-LP-003 / SF-CAN-002 | Canvas upsert calls `ensure_path_for_course`; cookie/QR unchanged |
| SF-LP-004 | path stores objectives and weekly budget |
| SF-LP-006 | `test_path_create_does_not_create_course_or_enrollment` |
| SF-DAT-001 | additive migration `0027`; idempotent backfill test |
| Ownership | `test_learning_path_ownership` |
| Course delete | `test_course_delete_archives_path` keeps resources and notebooks on the archived path |
| Archive stability | `test_archived_academic_path_stays_archived` |
| Facade kind | `test_course_backed_kind_cannot_change` |
| Canvas institution | `test_canvas_institution_uses_credential_base_url` |
| Child association | `test_new_course_resource_gets_learning_path`, `test_moving_resource_updates_learning_path` |
| Null updates | `test_null_required_path_fields_are_rejected` |
