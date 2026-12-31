# WP-P1-SF-02 Stage 3 evidence

**Branch:** `cursor/wp-p1-sf-02-e16f`  
**Environment:** local API tests; web typecheck

| Command | Result |
| --- | --- |
| `python3 -m pytest -q` | **173 passed** |
| `pnpm --filter @planner/web typecheck` | success |

| ID | Evidence |
| --- | --- |
| SF-BLD-001/002 | `test_save_creates_new_version_and_allows_duplicate_methods`; builder page with Up/Down buttons |
| SF-BLD-003 | keyboard/button reorder on `/study/builder` |
| SF-BLD-004 | `test_skip_stage_is_not_completed` |
| SF-BLD-005 | quiz can be added to any stage |
| SF-BLD-007 | `test_nl_template_proposal_is_not_saved` |
| SF-GAT-001 | `test_default_gate_failure_is_targeted_remediation` |
| SF-DAT-002 | templates saved through API versions |
| Legacy | `test_legacy_import_preserves_custom_steps` |
