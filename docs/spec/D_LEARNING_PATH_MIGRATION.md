# D. Universal Learning Path migration plan

**Master spec:** [`MASTER_SPEC.md`](MASTER_SPEC.md) §§4, 54, 60, 76  
**Amendments:** [`ADDENDUM_001.md`](ADDENDUM_001.md); OD-12  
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

Natural-language curriculum generation is a follow-on package after `WP-P1-LP-01`, not part of the initial migration. When implemented: parse intent into a draft path, user edits before save, do not enroll in external courses (spec §4).

## 7. Consistency contract (OD-12)

| Concern | Rule |
| --- | --- |
| Field authority | During facade period, `courses` remains authoritative for academic name/code/term/color/Canvas source. Path copies those fields and is updated in the same transaction. Path-only fields (objectives, weekly budget, nonacademic metadata) live on the path. |
| Legacy course API writes | Updating a course updates the associated path in the same transaction. Path writes that change academic facade fields update the course in the same transaction. |
| Canvas sync | Create/update course and path association transactionally. |
| Institution identity | External Canvas ids are namespaced by institution/connection (`base_url` or connection id), not only `(user_id, source_type, source_ref)`. Current unique index `uq_courses_user_canvas_source` is `(user_id, source_type, source_ref)` and does not include institution. `_upsert_course` also adopts manual courses by code/name. |
| Cross-user associations | Reject at service layer; add DB constraints where practical. |
| Repeated migration | No duplicate paths or associations. |
| Failed migration | Recover without partial path/course drift. |
| Course deletion | Define whether the path is archived, detached, or deleted. Learning history, notes, and resources must not be silently destroyed. Default: archive the academic path and retain history unless the user explicitly deletes learning data. |
| Downgrade after nonacademic paths exist | Preserve nonacademic path data. Do not drop `learning_paths` if any path lacks a course. |
| Fabricated evidence | Migration must not invent mastery, completion, or learning events. |

## 8. Data-loss risks

| Risk | Mitigation |
| --- | --- |
| Duplicate Canvas courses | Keep `0024` uniqueness and add institution/connection namespace before multi-institution use |
| Manual-course adoption | Test code/name adoption before adding path associations |
| Orphan study flows | Backfill path id before any UI switch |
| Notebooks with `course_id` SET NULL | Path association must not depend solely on course FK |
| Client localStorage templates keyed by `courseId` | Keep course keys until template migration (Phase 2) |
| iPad cached JS | Compatibility APIs remain until TestFlight clients update |

## 9. Rollback

Phase 1 migrations must downgrade by dropping new tables/columns only if no nonacademic paths exist, or by leaving additive tables in place and reverting application code. Prefer expand/contract: additive first, contract later.

## 10. Acceptance

- Existing user sees the same courses, files, notes, tasks, and in-progress StudyFlows.
- New user can create “Learn Piano” with no Canvas and no course.
- Canvas sync still creates academic structure and now also a path association.
- Ownership tests cover cross-user path access.
- Pre/post migration counts and key field values match.
- Institution-scoped Canvas identifiers do not collide across connections.
- Course deletion and downgrade preserve learning history as specified above.
- No fabricated mastery or learning events.

## 11. Out of scope for the migration package

Six-stage builder, knowledge graph, AI calendar, Canvas OAuth rewrite, and natural-language curriculum generation. Those consume Learning Paths later. `WP-P1-LP-01` must be usable without an LLM or educational institution.
