# D. Universal Learning Path migration plan

**Master spec:** [`MASTER_SPEC.md`](MASTER_SPEC.md) §§4, 54, 60, 76  
**Requirements:** SF-LP-001 … SF-LP-006, SF-PRD-001, SF-DAT-001  
**Baseline:** courses are the root entity (`apps/api/app/models/course.py`). Study flows require `course_id`.

No migration is executed in this Phase 0 run.

## 1. Goal

Users can organize academic and nonacademic learning without an LMS, without losing existing courses, resources, notebooks, tasks, or StudyFlow runs.

## 2. Compatibility rule

Every existing `courses` row becomes or maps to exactly one Learning Path of kind `academic_course`. Manual and Canvas courses both survive. Canvas remains optional.

Recommended model (subject to owner approval):

- `learning_paths` — user-owned generalized path
- `learning_paths.legacy_course_id` nullable unique — backfill link
- keep `courses` during transition so current APIs and UI keep working
- new APIs speak Learning Paths; course APIs remain as a compatibility facade

Do not drop `courses` in Phase 1.

## 3. Entity mapping

| Current | After Phase 1 |
| --- | --- |
| `courses` | Academic Learning Path + retained course row |
| Manual course | Path with `source=manual` |
| Canvas course (`source_type`/`source_ref`) | Path with Canvas association; unique constraint `0024` preserved |
| `tasks.course_id` | stays; also resolvable via path |
| `resources.course_id` | stays; path association added |
| `notebooks.course_id` | stays; path association added |
| `study_flows.course_id` NOT NULL | add nullable `learning_path_id`; backfill from course; later allow path-only flows |
| Course grade-summary | remains completion metric; not mastery |
| Dashboard/Courses nav | Courses remain reachable under Learning Paths |

## 4. Backfill algorithm

1. Add `learning_paths` and association columns (additive migration).
2. For each course, insert a path: title=`name`, metadata from code/term/color, `kind=academic_course`, copy Canvas source fields.
3. Set `legacy_course_id`.
4. Backfill `study_flows.learning_path_id` from `course_id`.
5. Dual-read: course pages resolve path; path pages can open existing course StudyFlows.
6. Only after UI and API clients use paths, consider relaxing `study_flows.course_id` nullability for nonacademic paths.

Idempotent backfill. Re-running must not duplicate paths.

## 5. Nonacademic creation

Phase 1 must allow creating a path with no course and no Canvas:

- title, description, objectives, weekly time budget
- optional NL create (can land after manual create)
- attach resources/notebooks without a course (`resources.course_id` is already nullable)

StudyFlow execution for path-only resources depends on Phase 2 engine work; Phase 1 exit is organization without LMS, not the full six-stage runtime.

## 6. Natural-language create

Parse intent into a draft path (prerequisites, curriculum proposal, workload). User edits before save. Do not enroll in external courses (spec §4).

## 7. Data-loss risks

| Risk | Mitigation |
| --- | --- |
| Duplicate Canvas courses | Keep `0024` unique `(user, source_type, source_ref)` |
| Orphan study flows | Backfill path id before any UI switch |
| Notebooks with `course_id` SET NULL | Path association must not depend solely on course FK |
| Client localStorage templates keyed by `courseId` | Keep course keys until template migration (Phase 2) |
| iPad cached JS | Compatibility APIs remain until TestFlight clients update |

## 8. Rollback

Phase 1 migrations must downgrade by dropping new tables/columns only if no nonacademic paths exist, or by leaving additive tables in place and reverting application code. Prefer expand/contract: additive first, contract later.

## 9. Acceptance

- Existing user sees the same courses, files, notes, tasks, and in-progress StudyFlows.
- New user can create “Learn Piano” with no Canvas and no course.
- Canvas sync still creates academic structure and now also a path association.
- Ownership tests cover cross-user path access.

## 10. Out of scope for the migration package

Six-stage builder, knowledge graph, AI calendar, Canvas OAuth rewrite. Those consume Learning Paths later.
