# WP-P1-CAL-02 Stage 1 plan — NL alternatives, approval, scoped reschedule

**Depends:** WP-P1-CAL-01  
**Requirements:** SF-CAL-001…005, SF-CAL-015, SF-PRD-002, SF-PRD-003, SFAI-004, SFAI-005  
**Baseline for this branch:** CAL-01 head until CAL-01 merges; then rebase onto `main`.

## In scope

- Deterministic natural-language intent parser for spec §28 fixtures (SFAI-004).
- Narrow intent model that may suggest typed constraints and never commits or relaxes hard constraints (SFAI-005). Deterministic baseline; no model training; no live provider required.
- Multiple meaningfully different feasible alternatives via documented profiles. Near-duplicates dropped. If only one feasible schedule exists, say so.
- Scoped reschedule: find a spot (move nothing), local, today, week, everything.
- Never silently move locks, delete tasks, or mark unfinished work complete.
- Persistent conversational calendar panel; proposals visually distinct from accepted entries; manual edit remains.
- Clarification only when missing information changes correctness. Show assumptions.

## File allowlist

- `docs/spec/wp/WP-P1-CAL-02_*`
- `apps/api/app/scheduling/intent.py`
- `apps/api/app/scheduling/alternatives.py`
- `apps/api/tests/fixtures/calendar_intent/*.json`
- `apps/api/tests/test_calendar_intent.py`
- `apps/api/tests/test_calendar_alternatives.py`
- `apps/api/app/api/routes/calendar.py` (intent/alternatives/reschedule routes)
- `apps/api/app/schemas/calendar.py`
- `apps/api/app/services/calendar.py`
- `apps/web/components/calendar-assistant.tsx`
- `apps/web/app/calendar/page.tsx` (mount assistant only)
- `apps/web/e2e/calendar-assistant.spec.ts`

## Out of scope

- External calendar writeback, Canvas cookie/QR, billing, production deploy.

## Tests

Intent fixtures, ambiguous dates, alternatives diversity, find-a-spot moves nothing, lock preservation, reject does not commit, timeout ≠ infeasible, UI panel distinguishes drafts.

## Rollback

Revert CAL-02 commits. CAL-01 solver APIs remain.
