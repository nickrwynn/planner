# WP-P1-LRN-01 Stage 3 evidence

**Branch:** `cursor/wp-p1-lrn-01-e16f`  
**Environment:** local API tests

| Command | Result |
| --- | --- |
| `python3 -m pytest -q` | **408 passed** |

| ID | Evidence |
| --- | --- |
| SF-AI-005 | `test_rubric_replaces_token_overlap_feedback`, `test_copied_summary_is_penalized`, `test_close_restatement_is_not_capped_as_a_copy`, `test_relationship_markers_need_source_overlap`, `test_empty_source_scores_zero`, `test_definitional_absolutes_are_not_automatic_misconceptions` |
| SF-LRN-003 | `test_prerequisite_branch_for_linear_independence`, `test_prerequisite_matching_accepts_plural_and_failed_item` |
| SF-LRN-004 / SF-LRN-007 | `test_confusion_switches_representation` |
| SF-AI-004 / SFAI-010 | `test_math_check_is_numeric_only`, `test_infinite_numeric_answers_match` |
| SF-TIC-001 | `test_tic_stops_at_first_independent_success` |
| SF-LRN-002 / SF-LRN-008 | `test_no_fixed_learning_styles` |
| SFAI-009 | methodology note: no raw-data training |
