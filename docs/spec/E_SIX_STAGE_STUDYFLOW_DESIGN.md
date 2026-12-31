# E. Six-stage StudyFlow design

**Master spec:** [`MASTER_SPEC.md`](MASTER_SPEC.md) §§5–10, 51, 77, 88  
**Amendments:** [`ADDENDUM_001.md`](ADDENDUM_001.md); OD-13, OD-14  
**Requirements:** SF-STG-*, SF-BLD-*, SF-REG-*, SF-CTL-001, SF-GAT-001, SF-UX-004, SF-EV-001  
**Baseline:** course-scoped excerpt loop; backend keys `read/highlight_ask/summarize/review`; UI actions comment/sample problem/summarize/flashcards/hide-recall/quiz. Current `study_flow_steps` uniqueness is `(run_id, step_key)`, which cannot represent duplicate methods.

## 1. User-facing model

A StudyFlow template belongs to a Learning Path, concept, or skill. It always shows six ordered stages:

1. Orientation  
2. Acquisition  
3. Comprehension  
4. Application  
5. Consolidation  
6. Retention and Transfer  

Stages define purpose. Methods define how. Acquisition/competence/retention engines stay internal (spec intro and §5).

A stage may be bypassed when competence is already demonstrated or the user configures an exception. Bypass is recorded as `skipped`, never `completed`.

## 2. Method registry

Each method definition (versioned):

- stable `method_id`
- display name, description
- supported stages (many-to-many)
- knowledge types
- config JSON schema
- input/output schema
- handler key
- assessment strategy
- assistance options
- duration estimate
- resource/AI/offline flags
- validation rules

Identity layers must stay distinct:

| Identity | Example |
| --- | --- |
| Method type | Quiz |
| Method version | Quiz v1 |
| Template method instance | First prerequisite quiz |
| Runtime activity instance | Acquisition quiz attempt 3 |
| Assessment attempt | Particular submission |

A user must be able to add multiple quizzes, summaries, or worked examples without identity collisions. The current unique `step_key` per run is insufficient and must be replaced in the M2 schema.

A method instance stores method id+version, stage, order, config, resources, estimated/actual duration, completion, assessment, assistance, attempts, feedback.

Initial registry should wrap **existing** actions rather than rewrite them:

| Existing action | Likely stages |
| --- | --- |
| Read aloud / PDF read | Orientation, Acquisition |
| Ask / comment | Acquisition, Comprehension |
| Sample problem | Application |
| Summarize / hide-recall | Comprehension, Consolidation |
| Flashcards | Consolidation, Retention |
| Quiz | Orientation diagnostic, Comprehension, Consolidation, Retention |

New methods (advance organizer, worked example, Feynman, practical exercise, etc.) land after the registry exists.

## 3. Templates and versioning

Server tables (conceptual): template, template version, stage slots, method instances.

Save creates a new version. Restore copies an old version forward. Runs pin the template version they started with.

Migrate current `localStorage` key `studyflow_template:{courseId}` and `progress_json.flow_template` into a server template on first open after upgrade. Keep local copy as cache only.

Default templates: general, mathematics, CS, engineering, science, humanities, languages, professional, certification, creative, physical, exam prep. Starting points only.

NL template generation proposes a six-stage template; user must accept.

## 4. Builder UI

- Six columns or stacked stage sections, always in order.
- Method library drawer.
- Drag into stage, reorder, move if compatible, duplicate, configure, disable, delete.
- Keyboard and button alternatives for every drag action (spec §§6, 53).
- Preview of the full sequence.
- Assign to path / concept / skill.

Current study-flows page (1631 lines) should host execution first; builder can be a separate route.

## 5. Execution engine

Run state is server-authoritative:

- current stage, current method instance
- remaining methods
- resources, ETA, assistance, confusion, assessment, remediation
- pause/resume across devices

Support offline/outside activities: user marks practical or instructor-led work complete with self-assessment; do not infer motor competence from quizzes (spec §18).

Do not force every method into the Ask chat.

## 6. Gates and remediation

Replace the single quiz `restart_sequence` default with configurable method/stage gates.

Failure policies: retry new items, repeat method, change explanation, worked example, prerequisite, previous stage, schedule practice, instructor feedback. Full restart only if explicitly configured.

Default adaptive response: targeted remediation (spec §10).

Map current quiz gate to a Consolidation method gate with owner-approved default policy (see OWNER_DECISIONS).

## 7. Control modes

- Manual: user edits template.
- AI-assisted: proposals require approval.
- Adaptive: changes only within approved bounds; permanent template edits need explicit authorization.

## 8. Persistence and sync

All template and run writes go through API with ownership checks. Use updated_at / version for conflict detection. Client may queue offline edits.

## 9. Migration of existing StudyFlows

OD-13: approve the six-stage mapping for **new** compatibility templates. Do not silently reorder in-progress runs.

1. Existing completed runs remain historical records.
2. Existing in-progress runs continue under their original sequence, or under an explicitly approved migration.
3. Legacy templates import without silently losing custom configurations.
4. New templates use the six-stage framework.
5. Missing historical stages remain unassessed, never marked complete.
6. Multi-device template conflicts are resolved explicitly; last-write-wins is not acceptable.
7. Preserve attempt history (`StepRecord`), save-to-notes, and schedule-on-calendar.
8. Keep the old excerpt UI until the new execution UI can open the same resource/page.
9. Do not retroactively treat old activities as mastery evidence.

## 9.1 Learning evidence from M2

Basic learning-event capture starts with the six-stage execution engine, not in M5:

- learning event schema
- method and template version tracking
- assessment attempts and assistance level
- active learning duration

Confusion/intervention outcomes and TIC begin in M4. Knowledge graph, probabilistic mastery, and advanced retention remain M5.

## 10. Tests (spec §88)

Six-stage order, placement, reorder, remove, duplicate, config validation, versioning, migration, bypass ≠ complete, gate success/failure, remediation, assisted vs independent, cross-device resume, nonacademic paths, accessible editing, AI failure, missing resources.

## 11. Out of scope for first StudyFlow package

Full knowledge graph, BKT, interactive simulation library, billing.
