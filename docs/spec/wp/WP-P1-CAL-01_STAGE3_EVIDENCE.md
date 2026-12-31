# WP-P1-CAL-01 Stage 3 evidence

**Package:** WP-P1-CAL-01 — Scheduling domain, solver, validator  
**Implementation commit:** `038e32764b0c268c30355dcfc29a45b9031eb0aa`  
**Branch:** `cursor/wp-p1-cal-01-6299`  
**Baseline:** `cf60f3e` (LP-01 on `main`)  
**Environment:** local Cloud Agent VM, Python 3.12.3, SQLite test DB, no Docker daemon. CI jobs on this PR are recorded after they finish. Unexecuted CI jobs are not marked passed.

## Commands and results

| Command | Result |
| --- | --- |
| `python3 -m pytest -q` from `apps/api` | **266 passed** (227 baseline + 39 calendar) |
| `python3 -m pytest -q tests/test_calendar_solver.py tests/test_calendar_api.py` | **39 passed** |
| Reliability subset `tests/test_jobs.py tests/test_indexing_pipeline.py tests/test_telemetry.py tests/test_resources.py tests/test_startup_config.py` | **86 passed** |
| `python3 scripts/check_web_api_contracts.py` | OK |
| `python3 apps/api/scripts/check_migrations.py` | Migration integrity OK (28 files); single head `0028` |

Solver tests ran with `CURSOR_API_KEY` and `OPENAI_API_KEY` unset.

## Acceptance checklist

| ID | Status | Evidence |
| --- | --- | --- |
| T-CAL-006 | pass | `test_calendar_domain_session_does_not_change_deadline` |
| T-CAL-007 | pass | overlap/sleep/deadline infeasible; hard relaxation rejected |
| T-CAL-008 | pass | solver + independent validator without LLM env |
| T-CAL-009 | pass | documented profile weights |
| T-CAL-010 | pass | shortfall reported; sleep protected |
| T-CAL-012 | pass | approve/stale/undo/reject API tests |
| T-CAL-OWN | pass | cross-user proposal/block 404 |
| T-CAL-87-* | pass | overlap, lock, split, dependency, travel, sleep, TZ/DST, timeout mapping, generated instances |

## Known limitations

- Conversational UI and NL intent are WP-P1-CAL-02.
- Personalized duration learning is WP-P2-INT-02B.
- Postgres migration upgrade was not executed on this VM (no Docker). CI `migrations` job is the remaining verification.
- LP-01 is on `main`. The `api_tests` job count pin is updated from 227 to 266 so the new calendar tests stay required. Calendar migration is revision `0028` after LP-01 took `0027`.
- Follow-up fixes cover preserved-session approval, restore/undo transactions, scoped windows, recurring remaining effort, and split checks that ignore preserved sessions.

## Release recommendation

Merge after this PR’s required checks pass. Do not deploy from this evidence alone.
