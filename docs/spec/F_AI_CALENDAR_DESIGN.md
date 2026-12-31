# F. AI calendar design

**Master spec:** [`MASTER_SPEC.md`](MASTER_SPEC.md) §§27–40, 50, 78, 87  
**Amendments:** [`ADDENDUM_001.md`](ADDENDUM_001.md), [`ADDENDUM_002.md`](ADDENDUM_002.md)  
**Requirements:** SF-CAL-001 … SF-CAL-015  
**Baseline:** manual month calendar over `tasks`; heuristic `/planner/next`. No optimizer, drafts, or external calendars.

Phase 3 may proceed in parallel with six-stage StudyFlows after Phase 0 foundations (spec dependency note).

## 1. Product behavior

The user describes responsibilities, deadlines, availability, and preferences in natural language or by editing the calendar. StudyFlows returns multiple feasible alternatives, explains trade-offs, and commits only after approval.

Manual editing remains available. Ordinary use must not require optimizer settings.

## 2. Domain model

Distinguish:

- **Task** — work to accomplish; owns deadline and remaining effort
- **Work session** — a scheduled block fulfilling part of a task
- **Event / fixed commitment** — class, appointment
- **Availability window**, recurrence, dependencies
- **Lock**, completion, calendar ownership, external ids
- **Schedule proposal** and **schedule version**

Rescheduling a session must not change the assignment deadline (spec §31).

Current `tasks` rows mix deadline items and calendar placements via `due_at` + `logistics_json`. Migration should add sessions without destroying existing planner items. Personal tasks (`course_id` null) already support nonacademic use.

## 3. Intent pipeline

1. Parse NL into structured intent (dates, durations, recurrence, constraints, preferences).
2. Resolve timezone and ambiguous dates; ask only if correctness depends on it.
3. Show inferred assumptions.
4. Load current calendar version, locks, tasks, availability, Learning Path workload when present.

Examples from spec §28 are acceptance fixtures.

## 4. Constraints

Hard: no unauthorized overlap, fixed classes, locks, required availability, minimum sleep, travel, dependencies, non-splittable tasks, feasible mandatory deadlines.

Soft: preferred hours, free evenings, less context switching, early completion, balance, low disruption, session length, breaks, cognitive load.

Never silently relax hard constraints. If infeasible, explain the conflict and offer explicit options. User approves any hard-constraint relaxation.

## 5. Optimization

Proposed solver: Google OR-Tools CP-SAT (owner verification).

Hybrid architecture per spec §33. LLM does not certify validity.

Manual and structured calendar operations, the solver, and the independent validator must work with every model provider disabled. A future intent model may propose typed constraints; it may not relax hard constraints or commit a schedule. See adopted [`ADDENDUM_002.md`](ADDENDUM_002.md). SFAI-004/005 attach to CAL-02 and do not block CAL-01.

Profiles: Balanced, Front-loaded, Performance-oriented, Low-stress, Deep work, Custom. Alternatives must differ meaningfully. If only one feasible schedule exists, say so.

Conceptual objective (spec §34) with documented weights or lexicographic priorities. Disruption penalty (spec §35) when modifying an accepted schedule.

Solver outcomes must be distinct:

| Status | Meaning |
| --- | --- |
| OPTIMAL | Best solution established under the defined objective |
| FEASIBLE | Valid solution found; optimality not established |
| INFEASIBLE | Solver established that no solution satisfies the modeled constraints |
| UNKNOWN / TIMEOUT | Solver has not established feasibility or infeasibility |
| INVALID_INPUT | Scheduling inputs are invalid or incomplete |
| STALE_PROPOSAL | Calendar changed since proposal generation |

A timeout must never be presented as proof that no schedule exists.

The independent validator must check more than overlap. It independently verifies task coverage, required work duration, remaining effort, deadline integrity, locks, completed history, travel/setup, dependencies, split restrictions, recurrence, availability, time zones and DST, authorized rescheduling scope, and absence of silently dropped commitments. Generated combinatorial tests are required for larger calendars, not only hand-written examples.

## 6. Rescheduling scopes

| User intent | Scope |
| --- | --- |
| Find a spot | Insert the new activity; move **no** existing activity |
| Adjust locally | Move flexible activities within a defined local window |
| Replan today | Reorganize remaining flexible activities today |
| Replan this week | Reorganize remaining flexible activities this week |
| Replan everything | Reorganize the remaining planning horizon |

Even full regeneration preserves locked commitments, completed history, and underlying task deadlines.

If insertion requires disruption, offer minimal disruption, redistribution, and wider replan. Preserve completed history. Never silently delete tasks or mark unfinished work done.

## 7. Workload feasibility

Compare required effort to **schedulable** capacity, not just free hours. If shortfall exists, say so and offer deferral, reduce optional work, change targets, or explicitly approved extra time. Do not consume protected sleep or fixed commitments automatically.

## 8. Versioning and commit

Every generation is a draft proposal referencing `calendar_version`.

Support compare, change summary, approve, reject, undo, restore, locks, partial regeneration, audit.

On approve: revalidate against current version; abort if stale; commit transactionally; prevent duplicate sessions.

## 9. UI (spec §50)

Persistent conversational panel plus calendar. Proposals visually distinct from accepted entries. Side-by-side compare when useful. Advanced weights hidden until requested.

Reuse current month grid as the accepted-schedule view.

## 10. Learning integration

Basic learning-to-calendar integration can begin after M2 and M3: stage/session demand, estimated duration, exam dates. Mastery- and retention-aware scheduling additionally depends on M5. Calendar allocates; user approves changes. Not all six stages need one sitting (spec §40).

## 11. External calendars

Later: Google, Apple, Outlook via official APIs. Ownership rules, import/export, recurrence, DST, duplicate prevention, disconnect. No writes without authorization.

Canvas deadlines already import as tasks; keep that path.

## 12. Duration learning

Record estimated vs actual active time, interruptions, remaining effort. Improve estimates with uncertainty buffers. Allow user correction. Do not equate time spent with productivity.

## 13. Tests (spec §87)

Overlap, locks, deadlines, infeasible load, split/non-split, recurrence, dependencies, travel, sleep, TZ/DST, ambiguous NL dates, invalid durations, concurrent edits, stale proposals, duplicate external events, partial/full regen, rollback, rejection, unauthorized external writes, solver timeout/infeasibility, independent validator.

LLM-described validity is never sufficient.

## 14. Out of scope for first calendar package

Reinforcement-learning scheduling, full external calendar writeback, billing limits (stub a budget hook only).
