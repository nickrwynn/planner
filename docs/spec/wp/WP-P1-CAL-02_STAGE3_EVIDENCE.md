# WP-P1-CAL-02 Stage 3 evidence

**Package:** WP-P1-CAL-02  
**Branch:** `cursor/wp-p1-cal-02-6299`  
**Baseline:** `b7a7d07` (UX-01 on `main`)  
**Environment:** local Python 3.12.3 SQLite; web typecheck/lint. Unexecuted CI is not marked passed.

## Commands and results

| Command | Result |
| --- | --- |
| `python3 -m pytest -q` from `apps/api` | **358 passed** (335 baseline + 23 CAL-02) |
| `python3 -m pytest -q tests/test_calendar_intent.py tests/test_calendar_alternatives.py` | **19 passed** |
| `pnpm --filter @planner/web typecheck` | pass |
| `pnpm --filter @planner/web lint` | pass (pre-existing hook warnings only) |

Playwright `e2e/calendar-assistant.spec.ts` was added and not executed on this VM (no Compose stack).

## Acceptance

- Spec §28 fixtures parse without an LLM.
- Intent suggestions set `may_commit=false` and `may_relax_hard_constraints=false`.
- Alternatives drop duplicate signatures; drafts are not committed until approve.
- Intent text does not create tasks, events, or constraints until approve. Reject leaves those writes unapplied.
- Find-a-spot alternatives keep existing session times.
- Reject leaves accepted work sessions unchanged.
- Approved work sessions are loaded from `/calendar/blocks` onto the month grid and day timeline.
- Failed approval rolls back intent tasks, events, and Saturday blocks with the schedule write.
- A sleep request cannot lower an existing minimum, a duration multiplier does not double unrelated tasks, and a parsed today scope stays inside the local day.
- An unnamed assignment request doubles the single assignment-typed task, incidental titles are not treated as the referenced work, and newly parsed tasks from the same sentence are not doubled.
- The Saturday window used for a draft is stored on that draft and reused at approval.

## Limitations

- Deterministic parser covers the listed fixtures, not unrestricted English.
- UX-01 is on `main`. The `api_tests` count pin is 358. The dev e2e pin is 83. No new Alembic revision; the single head is `0030` after billing `0029`.
- Duration matching uses the duration sentence only. Approval stores the multiplied `estimated_minutes`. Undo removes intent-created tasks and restores prior estimates.
