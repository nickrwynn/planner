# WP-P0-AI-01 Stage 3 evidence

**Candidate branch:** `cursor/wp-p0-ai-01-e16f`  
**Baseline:** `3d6af0e7ea82c21d6e549b3c2231167dfe017f07`  
**Environment:** local API unit tests, Python 3.12, SQLite, no live Cursor key  
**Gate 0C:** not declared

## Commands and results

| Command | Result |
| --- | --- |
| `python3 -m pytest -q` from `apps/api` | **174 passed** |
| `python3 -m pytest -q tests/test_ai_isolation.py tests/test_ai_budgets.py tests/test_ai_eval_harness.py tests/test_ai_citations.py` | included in the 174 |

Unexecuted: live Cursor isolation against a real agent process; production deploy; GitHub Actions on this SHA (recorded after CI reports). Do not treat those as passed.

## Requirement evidence

| ID | Evidence |
| --- | --- |
| SF-SEC-004 | `test_cursor_isolation_options_deny_tools_and_enable_sandbox`, `test_untrusted_wrapper_keeps_injection_as_data`, `test_ask_does_not_retrieve_other_users_chunks` |
| SF-AI-001 | provider inventory on `GET /ai/usage`; Cursor remains adapter |
| SF-AI-003 | existing `test_ai_ask_returns_grounded_citations_when_model_references_invalid_source` still passes; Ask wraps sources |
| SFAI-001 | isolation + budget hooks |
| SFAI-002 | `docs/spec/ai/SFAI-002_EVAL_DESIGN.md`, `test_synthetic_eval_harness_passes_offline` |
| SFAI-003 | `test_local_inference_benchmark_does_not_promote` |
| SFAI-011 | `test_capability_routing_keeps_math_deterministic`; quantization deferred |
| SFAI-012 | `test_usage_ledger_records_tokens`, `test_daily_request_cap_fail_closed`, `test_failed_reserved_ask_counts_toward_request_cap`, `test_completed_request_token_cap_is_enforced`, `test_handwriting_cap_rejection_keeps_spent_tokens`, `test_summary_cap_rejection_discards_artifact`, `test_reserved_token_hold_blocks_concurrent_token_cap`, `test_summary_parse_failure_keeps_spent_tokens`, `test_handwriting_empty_result_keeps_spent_tokens`, `test_ask_ledger_failure_keeps_spent_tokens`, `test_pre_provider_summary_failure_releases_token_hold`, `test_pre_provider_handwriting_failure_releases_token_hold`, `test_provider_failure_without_usage_keeps_token_hold` |

## Caps

Placeholder config only. Owner numbers remain TODO in `OWNER_DECISIONS.md`.

## CI

Pending PR checks on the rebased candidate. The CI pin matches the 174 collected API tests.
