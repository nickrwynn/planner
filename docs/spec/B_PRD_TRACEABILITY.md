# B. Master product requirements and traceability

**Master spec:** [`MASTER_SPEC.md`](MASTER_SPEC.md)  
**Baseline:** `9d02363` / iOS build 22  
**Status values:** `implemented` · `partial` · `missing` · `conflict` · `deferred`

Requirement IDs are stable. Later work packages must cite these IDs. Spec section numbers are the source of truth for wording.

Non-negotiables from spec §93 are marked **NN**.

## How to read this matrix

- **ID** — stable requirement identifier.
- **Spec** — master spec section.
- **Requirement** — shortened statement; the spec wording governs.
- **Current** — repository status at baseline.
- **Phase** — roadmap phase from spec §§75–83.

## Product mandate and principles

| ID | Spec | Requirement | Current | Phase |
| --- | --- | --- | --- | --- |
| SF-GOV-001 | 1, 84, 93.12 **NN** | Evolve the existing repo through controlled work packages; Phase 0 audit before major implementation | partial (this Phase 0 pack) | 0 |
| SF-GOV-002 | 84 | Separate approved requirements from assumptions; do not silently resolve owner decisions | partial (see OWNER_DECISIONS) | 0 |
| SF-PRD-001 | 2, 3.1, 93.1 **NN** | Universal learning; LMS/university affiliation not required | conflict (course/LMS-centered IA) | 1 |
| SF-PRD-002 | 2 | Reduce schedule-construction friction and initial-learning frustration | partial (manual calendar; Ask/StudyFlows) | 3, 4 |
| SF-PRD-003 | 3.9, 93.8 **NN** | AI changes inspectable, configurable, reversible, approval-gated | missing | 2–6 |
| SF-PRD-004 | 3.7, 93.9 **NN** | Distinguish learning outcomes from activity completion | conflict (completion %, token-overlap scores, quiz mastery mixed) | 4, 5 |
| SF-PRD-005 | 3.10, 93.11 **NN** | Prioritize security, correctness, privacy, data integrity | partial | 0 |
| SF-PRD-006 | 1, 93.10 **NN** | Preserve working functionality where practical | implemented as intent; not yet a migration | all |

## Learning Paths

| ID | Spec | Requirement | Current | Phase |
| --- | --- | --- | --- | --- |
| SF-LP-001 | 4 | Generalized Learning Path entity for any subject or skill | missing | 1 |
| SF-LP-002 | 4 | Manual academic courses remain supported | implemented as `courses` | 1 |
| SF-LP-003 | 4 | Canvas courses can create or associate Learning Paths | missing (Canvas creates courses) | 1, 7 |
| SF-LP-004 | 4 | Path fields: objectives, competence, prerequisites, curriculum, concepts, skills, resources, notes, templates, runs, assessments, progress, mastery/retention, calendar, effort, dependencies | missing / partial via courses | 1, 5 |
| SF-LP-005 | 4 | Create a Learning Path manually or by natural language | missing | 1 |
| SF-LP-006 | 4 | Do not automatically enroll or purchase external courses | n/a (no such feature) | 1 |

## Six-stage StudyFlow

| ID | Spec | Requirement | Current | Phase |
| --- | --- | --- | --- | --- |
| SF-STG-001 | 5, 93.2 **NN** | Unified six-stage lifecycle: Orientation, Acquisition, Comprehension, Application, Consolidation, Retention and Transfer | missing | 2 |
| SF-STG-002 | 5 | Acquisition/competence/retention engines are internal, not competing user sequences | n/a | 2, 5 |
| SF-BLD-001 | 6, 93.3 **NN** | Visual builder showing all six stages; drag-and-drop methods | missing | 2 |
| SF-BLD-002 | 6 | Reorder, move compatible methods, duplicate, configure, enable/disable, gates, save/duplicate/rename templates, assign to paths/concepts, restore versions, preview | partial (local step list, no stages/versions) | 2 |
| SF-BLD-003 | 6 | Mouse, keyboard, touch, Pencil; accessible non-drag alternatives | missing | 2, 7 |
| SF-BLD-004 | 6 | Stage bypass allowed; skipped ≠ completed | missing | 2 |
| SF-BLD-005 | 6.1 | Methods not restricted to one stage; purpose depends on placement | missing | 2 |
| SF-BLD-006 | 6.2 | Default templates for listed subject families | missing | 2 |
| SF-BLD-007 | 6.3 | NL template proposal; user inspects before adopt | missing | 2 |
| SF-REG-001 | 7 | Modular method registry with stable IDs, schemas, handlers, versioning | missing (hardcoded UI actions) | 2 |
| SF-REG-002 | 8 | Server-persisted method configuration, cross-device | conflict (localStorage templates) | 2 |
| SF-CTL-001 | 9 | Manual / AI-assisted / Adaptive control modes | missing | 2, 5 |
| SF-GAT-001 | 10 | Method- and stage-level gates; targeted remediation default | partial (quiz gate, default restart_sequence) | 2, 4 |

## Initial learning and instructional intelligence

| ID | Spec | Requirement | Current | Phase |
| --- | --- | --- | --- | --- |
| SF-LRN-001 | 11, 93.4 **NN** | Optimize initial understanding, not only flashcards/quizzes | partial | 4 |
| SF-LRN-002 | 12 | Research/methodology document; no fixed learning-style categories | missing | 4 |
| SF-LRN-003 | 13 | Prerequisite diagnosis and targeted remediation | missing | 4 |
| SF-LRN-004 | 14 | Multiple instructional representations; change approach when explanation fails | partial (Ask, read aloud, sample problems) | 4 |
| SF-LRN-005 | 15 | Validated interactive components; sandbox generated code | missing | 4 |
| SF-LRN-006 | 16 | Progressive assistance; assisted ≠ unassisted competence | missing | 4 |
| SF-LRN-007 | 17 | Prominent confusion control and targeted interventions | missing | 4 |
| SF-LRN-008 | 18 | Declarative, conceptual, procedural, perceptual, motor categories | missing | 4, 5 |

## Knowledge model

| ID | Spec | Requirement | Current | Phase |
| --- | --- | --- | --- | --- |
| SF-KG-001 | 19 | Persistent knowledge/skill graph in PostgreSQL first | missing | 5 |
| SF-KG-002 | 19 | AI graph edits have provenance, confidence, user correction | missing | 5 |
| SF-LS-001 | 20–21 | Learner state; distinguish mastery vs retention; competence dimensions | partial (client mastery/comprehension %) | 5 |
| SF-EV-001 | 22 | Server-authoritative learning event ledger | missing | 5 |
| SF-MS-001 | 23 | Transparent mastery rules; BKT only as evaluated candidate | missing | 5 |
| SF-RET-001 | 24 | Retention scheduling; evaluate FSRS | missing | 5 |
| SF-TIC-001 | 25 | Time to Initial Competence metric; do not sacrifice retention | missing | 4, 5 |
| SF-ME-001 | 26 | Method/template effectiveness with uncertainty | missing | 5 |

## AI calendar

| ID | Spec | Requirement | Current | Phase |
| --- | --- | --- | --- | --- |
| SF-CAL-001 | 27, 93.5 **NN** | Flagship NL scheduling; multiple feasible alternatives; academic and nonacademic | missing | 3 |
| SF-CAL-002 | 28 | NL intent parsing; clarify only when needed; show assumptions; keep manual edit | missing | 3 |
| SF-CAL-003 | 29 | Distinct profiles; do not fake near-duplicate alternatives | missing | 3 |
| SF-CAL-004 | 30, 93.6 **NN** | Find a spot, local adjust, replan today/week/everything | missing | 3 |
| SF-CAL-005 | 30 | Never silently move locks, delete tasks, or mark unfinished work complete | n/a | 3 |
| SF-CAL-006 | 31 | Domain model including task vs work session | partial (tasks only) | 3 |
| SF-CAL-007 | 32 | Hard vs soft constraints; explain infeasibility; user approves hard-constraint relaxation | missing | 3 |
| SF-CAL-008 | 33 | Hybrid LLM + optimizer + independent validator; solver testable without LLM | missing | 3 |
| SF-CAL-009 | 34–35 | Documented objectives; stability/disruption penalty | missing | 3 |
| SF-CAL-010 | 36 | Workload feasibility; do not pretend infeasible load fits | missing | 3 |
| SF-CAL-011 | 37 | Personalized duration estimates with uncertainty | missing | 3, 6 |
| SF-CAL-012 | 38 | Draft versions, compare, approve, undo, restore, optimistic concurrency | missing | 3 |
| SF-CAL-013 | 39 | Official calendar integrations over time | missing (Drive only) | 7 |
| SF-CAL-014 | 40, 93.7 **NN** | Learning engine and calendar share state | partial (schedule excerpt) | 6 |
| SF-CAL-015 | 50 | Persistent conversational calendar UI; distinguish proposals from accepted events | missing | 3, 7 |

## AI architecture

| ID | Spec | Requirement | Current | Phase |
| --- | --- | --- | --- | --- |
| SF-AI-001 | 41 | Provider-independent orchestration; Cursor may remain during migration | partial (Cursor-only chat) | 0–8 |
| SF-AI-002 | 42 | Model routing, timeouts, retries, budgets, cost logs | partial (`ai_usage_logs`) | 8 |
| SF-AI-003 | 43 | Source-grounded answers; no invented citations; treat uploads as untrusted | partial (citations; weak injection defense) | 4, 0 |
| SF-AI-004 | 44 | Deterministic math/code validation where reliable | missing | 4 |
| SF-AI-005 | 45 | Replace token-overlap summary scoring | conflict | 4 |

## UX

| ID | Spec | Requirement | Current | Phase |
| --- | --- | --- | --- | --- |
| SF-UX-001 | 46–47 | Dashboard answers what to do/learn/next/progress/schedule realism | partial | 7 |
| SF-UX-002 | 48 | Proposed nav: Today, Calendar, Learning Paths, Study, Library, Insights | missing | 7 |
| SF-UX-003 | 49 | Unified learning workspace, collapsible panes, focused modes | partial (PDF + notebook + agent dock) | 7 |
| SF-UX-004 | 51 | StudyFlow execution UI; pause/resume; outside-app activities | partial | 2, 7 |
| SF-UX-005 | 52 | Preserve/improve notes, PDF, handwriting, Pencil | implemented / partial | 7 |
| SF-UX-006 | 53 | Accessibility without requiring disability disclosure | partial (themes, axe smoke) | 7 |

## Integrations and resources

| ID | Spec | Requirement | Current | Phase |
| --- | --- | --- | --- | --- |
| SF-CAN-001 | 54 | Preserve Canvas; prefer authorized OAuth; review cookie/QR | partial / conflict | 0, 7 |
| SF-CAN-002 | 54 | Manual alternatives if Canvas unavailable | implemented | 1 |
| SF-SYL-001 | 55 | AI syllabus extraction with review, not silent authority | missing | 7 |
| SF-GRD-001 | 56 | Do not mislabel completion as academic grade; forecast only with real grading data | partial (UI says complete) | 7 |
| SF-RES-001 | 57 | Universal resource types; respect copyright | partial | 7 |
| SF-SRC-001 | 58 | FTS + semantic + hybrid; pgvector when justified | partial | 5, 7 |

## Architecture, data, API

| ID | Spec | Requirement | Current | Phase |
| --- | --- | --- | --- | --- |
| SF-ARC-001 | 59 | Retain modular monolith; domain modules | partial | 0–8 |
| SF-DAT-001 | 60 | Evolve schema; reuse entities; safe migrations | implemented process; new entities missing | 1–6 |
| SF-DAT-002 | 61 | Server-authoritative learning/calendar/notes; no permanent localStorage dependence | conflict | 1–3 |
| SF-API-001 | 62 | Typed APIs, ownership checks, idempotency | partial | all |

## Security, reliability, commercial

| ID | Spec | Requirement | Current | Phase |
| --- | --- | --- | --- | --- |
| SF-SEC-001 | 63 | Investigate Invalid bearer token; session recovery; no raw token errors | missing recovery; issue reproduced from code | 0 |
| SF-SEC-002 | 64 | Short-lived access tokens, refresh, revoke, secure storage, account-claim protection, stable secrets | missing / conflict | 0 |
| SF-SEC-003 | 65 | Do not expose Postgres/Redis; standard AEAD; TLS; CSP; rate limits | conflict / partial | 0 |
| SF-SEC-004 | 66 | AI tenant isolation, injection resistance, tool allowlists, cost limits | partial | 0, 8 |
| SF-SEC-005 | 67 | Privacy/compliance review; no unsupported legal claims | missing | 8 |
| SF-OPS-001 | 68 | Reproducible deploy, stable secrets, durable storage, backups, rollback | partial / conflict | 0 |
| SF-OPS-002 | 69 | Observability without logging secrets or raw documents | partial | 0, 8 |
| SF-COM-001 | 70–74 | Positioning, freemium hypotheses, beta progression, metrics | missing | 8 |
| SF-TST-001 | 87–89 | Scheduling, learning, and security test requirements; production-mode auth e2e | missing | 0–8 |
| SF-DEF-001 | 91 | Do not prematurely add K8s, graph DB, vector DB, multi-agent, etc. | currently respected | all |

## Traceability to work packages

See [`H_IMPLEMENTATION_TRACKER.md`](H_IMPLEMENTATION_TRACKER.md). Every WP lists requirement IDs.

## Contradictions (existing product vs spec)

These are not silently resolved. Owner decisions are listed in [`OWNER_DECISIONS.md`](OWNER_DECISIONS.md).

1. Product is course/Canvas-centered; spec requires LMS-optional Learning Paths.
2. Current “StudyFlows” are excerpt retrieval sequences; spec requires six stages.
3. Templates and some bookmarks live in `localStorage`; spec requires server authority.
4. Quiz gate default is `restart_sequence`; spec default is targeted remediation.
5. Summary scoring is token overlap; spec requires meaningful rubrics.
6. Calendar is manual tasks; spec requires NL multi-alternative generation.
7. Completion metrics can be read as progress; spec forbids equating completion with competence.
8. Canvas cookie/QR auth exists; spec requires policy review before expanding unofficial credential handling.
9. Dashboard is settings-heavy; spec wants Today-style priorities.
10. AI is a general Cursor agent; spec wants provider-independent orchestration and untrusted-input handling.
