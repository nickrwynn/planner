# WP-P1-CAL-01 Stage 1 plan — Scheduling domain, solver, validator

**Status:** Stage 1 plan for implementation. Gate 0B is still open on `main`; this package proceeds against current `main` under the owner’s parallel-build instruction, using existing `get_current_user` ownership checks and synthetic test data only.  
**Pinned runtime baseline:** `d16d225` (`main` after spec docs).  
**Depends:** Gate 0B (tracker). Parallel with WP-P1-SF-01. Learning Paths optional.  
**This document authorizes only WP-P1-CAL-01.** Natural-language intent, conversational UI, and scoped reschedule UX belong to WP-P1-CAL-02.

## 1. Pinned identities

| Field | Value |
| --- | --- |
| Repository | `nickrwynn/planner` |
| Runtime baseline | `d16d225` |
| Governing spec | `MASTER_SPEC.md` §§31–38, 87; `F_AI_CALENDAR_DESIGN.md`; `OWNER_DECISIONS.md` (OR-Tools CP-SAT) |
| Requirements | SF-CAL-006, SF-CAL-007, SF-CAL-008, SF-CAL-009, SF-CAL-010, SF-CAL-012, SF-DAT-002, SF-API-001, SF-TST-001 |

SF-CAL-011 (personalized duration learning) is owned by WP-P2-INT-02B. This package stores estimated/actual/remaining effort on the domain model only.

## 2. Exact implementation scope and file allowlist

### In scope

- Distinguish tasks (deadline + remaining effort) from scheduled work sessions.
- Persist events, fixed/flexible commitments, availability, recurrence, dependencies, locks, completion, travel/setup/recovery, calendar ownership, external ids, and schedule versions.
- Additive migration; existing `tasks` rows and the manual month calendar remain usable.
- Deterministic OR-Tools CP-SAT solver, independently testable with every LLM disabled.
- Independent validator covering overlap, coverage, duration, remaining effort, deadlines, locks, completed history, travel/setup, dependencies, split restrictions, recurrence, availability, time zones/DST, reschedule scope, and dropped commitments.
- Hard vs soft constraints; never silently relax hard constraints; explain infeasibility.
- Documented profile weights and disruption penalty.
- Workload feasibility against schedulable capacity, not raw free hours.
- Draft proposals referencing `calendar_version`; compare, approve, reject, undo, restore; optimistic concurrency; stale proposals abort.
- Solver statuses: OPTIMAL, FEASIBLE, INFEASIBLE, UNKNOWN/TIMEOUT, INVALID_INPUT, STALE_PROPOSAL.
- Ownership checks on every calendar endpoint.

### Out of scope

- Natural-language parsing, conversational calendar UI, alternative ranking UX (CAL-02).
- External calendar writeback (INTG-01).
- Learning-to-calendar demand (INT-02A/B).
- Canvas cookie/QR changes.
- Production deploy, secret rotation, iOS build bump.
- Weakening or skipping existing tests.

### File allowlist

- `docs/spec/wp/WP-P1-CAL-01_STAGE1_PLAN.md`
- `docs/spec/wp/WP-P1-CAL-01_STAGE3_EVIDENCE.md`
- `docs/spec/wp/WP-P1-CAL-01_OWNER_RUNBOOK.md`
- `apps/api/requirements.txt` (ortools + protobuf pin only)
- `apps/api/alembic/versions/0028_calendar_scheduling_domain.py`
- `apps/api/app/models/calendar.py`
- `apps/api/app/db/base.py` (model imports)
- `apps/api/app/schemas/calendar.py`
- `apps/api/app/scheduling/**`
- `apps/api/app/services/calendar.py`
- `apps/api/app/api/routes/calendar.py`
- `apps/api/app/main.py` (router include only)
- `apps/api/tests/test_calendar_*.py`
- `docs/api/README.md` (route group listing)

No web UI rewrite. No changes to Canvas, auth, CI workflow, or existing task routes except as required for calendar_version bumps on task deadline edits if those edits would otherwise leave proposals silently valid. Prefer calendar-owned mutations for version increments; task `due_at` changes that affect scheduling increment the owner’s calendar version from the calendar service when sessions exist.

## 3. Requirement-to-control-to-test matrix

| Requirement | Control | Test |
| --- | --- | --- |
| SF-CAL-006 | Task vs work session; domain fields | T-CAL-006 |
| SF-CAL-007 | Hard/soft split; infeasibility explanation; no silent relaxation | T-CAL-007 |
| SF-CAL-008 | CP-SAT + independent validator; no LLM | T-CAL-008 |
| SF-CAL-009 | Documented weights; disruption penalty | T-CAL-009 |
| SF-CAL-010 | Schedulable capacity vs required effort | T-CAL-010 |
| SF-CAL-012 | Drafts, version, approve/undo/restore, stale abort | T-CAL-012 |
| SF-DAT-002 | Server-authoritative calendar tables | T-CAL-012 |
| SF-API-001 | Ownership on calendar routes | T-CAL-OWN |
| SF-TST-001 | Spec §87 scheduling cases that do not require NL or external calendars | T-CAL-87-* |

## 4. Domain and solver design

- Slot size: 15 minutes. Horizon supplied by the caller.
- User timezone via IANA name; DST handled with `zoneinfo`.
- Existing calendar `tasks` with `logistics_json.kind == "event"` and `due_at` are treated as fixed commitments when building a problem, without rewriting those rows.
- Work sessions never change `tasks.due_at`.
- Profiles: Balanced, Front-loaded, Performance-oriented, Low-stress, Deep work, Custom. Weights documented in `apps/api/app/scheduling/objectives.py`.
- Find-a-spot scope (used later by CAL-02) is implemented in the solver now: insert only; move no existing activity.
- Timeout is UNKNOWN/TIMEOUT, never INFEASIBLE.

## 5. Test matrix

| ID | Case | Expected |
| --- | --- | --- |
| T-CAL-006 | Create task + two sessions; reschedule session | deadline unchanged |
| T-CAL-007 | Overlap / lock / sleep conflict | INFEASIBLE + explanation; hard constraints intact |
| T-CAL-008 | Solve with no model provider env | OPTIMAL or FEASIBLE; validator independently agrees |
| T-CAL-009 | Two profiles on same input | documented weights; disruption counted when moving |
| T-CAL-010 | Required effort > schedulable capacity | shortfall reported; sleep/fixed not consumed |
| T-CAL-012 | Approve after concurrent edit | STALE_PROPOSAL; undo restores prior version |
| T-CAL-OWN | User B reads user A proposal | 404 |
| T-CAL-87-OVERLAP | overlapping flexible sessions | rejected by validator |
| T-CAL-87-LOCK | locked session | not moved |
| T-CAL-87-SPLIT | non-splittable task | one contiguous session |
| T-CAL-87-DEP | dependency | successor starts after predecessor |
| T-CAL-87-TRAVEL | travel buffer | gap enforced |
| T-CAL-87-SLEEP | min sleep | sleep window blocked |
| T-CAL-87-TZ | America/New_York DST spring-forward | local sleep hours preserved |
| T-CAL-87-TIMEOUT | tiny timeout | UNKNOWN/TIMEOUT, not INFEASIBLE |
| T-CAL-87-GEN | generated combinatorial instances | validator agrees with solver |

Existing API tests must still pass. Do not skip.

## 6. Rollback

Downgrade `0028`. Drop calendar scheduling tables. Existing `tasks` and manual calendar remain. Revert the commits.

## 7. Stage 2 acceptance

1. Domain distinguishes tasks and work sessions.
2. Solver runs in unit tests with LLM/provider env unset.
3. Validator is independent of solver internals.
4. Hard constraints are never silently relaxed.
5. Infeasible load is reported with shortfall.
6. Proposals are drafts until approve; stale approve fails.
7. Cross-user access denied.
8. Existing tests preserved.
9. Evidence lists commands, counts, and SHA. Unexecuted tests are not marked passed.
