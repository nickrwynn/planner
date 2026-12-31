# WP-P1-CAL-02 Stage 3 evidence

**Package:** WP-P1-CAL-02  
**Branch:** `cursor/wp-p1-cal-02-6299` (stacked on CAL-01 until CAL-01 merges)  
**Environment:** local Python 3.12.3 SQLite; web typecheck/lint. Unexecuted CI is not marked passed.

## Commands and results

| Command | Result |
| --- | --- |
| `python3 -m pytest -q` from `apps/api` | **176 passed** |
| `python3 -m pytest -q tests/test_calendar_intent.py tests/test_calendar_alternatives.py` | **8 passed** |
| `pnpm --filter @planner/web typecheck` | pass |
| `pnpm --filter @planner/web lint` | pass (pre-existing hook warnings only) |

Playwright `e2e/calendar-assistant.spec.ts` was added and not executed on this VM (no Compose stack).

## Acceptance

- Spec §28 fixtures parse without an LLM.
- Intent suggestions set `may_commit=false` and `may_relax_hard_constraints=false`.
- Alternatives drop duplicate signatures; drafts are not committed until approve.
- Find-a-spot alternatives keep existing session times.
- Reject leaves accepted work sessions unchanged.

## Limitations

- Deterministic parser covers the listed fixtures, not unrestricted English.
- Merge waits on CI-01 and CAL-01.
