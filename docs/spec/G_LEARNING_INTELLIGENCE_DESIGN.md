# G. Learning intelligence design

**Master spec:** [`MASTER_SPEC.md`](MASTER_SPEC.md) Part II–III, §§79–80  
**Amendments:** [`ADDENDUM_001.md`](ADDENDUM_001.md), [`ADDENDUM_002.md`](ADDENDUM_002.md)  
**Requirements:** SF-LRN-*, SF-KG-*, SF-LS-*, SF-EV-*, SF-MS-*, SF-RET-*, SF-TIC-001, SF-ME-001  
**Baseline:** client effort timers, quiz/recall mastery %, token-overlap comprehension, Ask/Study Lab generation. No graph, ledger, or retention scheduler.

Early product value must not wait on months of personalized data (spec commercial note). Descriptive analytics first.

Adopted tutoring direction: deterministic assessment first; any teaching model is evaluated against that baseline and does not train on raw learner data by default. See [`ADDENDUM_002.md`](ADDENDUM_002.md). SFAI-008/009/010 are approved requirements and are not implemented.

## 1. Initial learning (Phase 4)

Goal: minimize time and unnecessary frustration to first genuine understanding, without removing productive effort (spec §§3.6, 11).

Distinguish exposure, initial understanding, comprehension, independent application, consolidation, retention, transfer. Recognition, reading completion, and multiple-choice guessing are not understanding.

### 1.1 Prerequisite diagnosis

Before complex material, check prerequisite readiness using brief items, user-reported experience, history, misconceptions, and curriculum dependencies. Avoid over-testing demonstrated competence.

Example from spec §13: linear independence failures may be linear-combination gaps.

### 1.2 Representations and confusion

Support intuitive, formal, notation, visual, concrete, analogy, interactive, audio, procedural, expert, real-world forms. If an explanation fails, change representation.

Prominent “I’m not understanding this” control. Diagnose missing prerequisite, terminology, abstraction, notation, density, misconception, procedure, intuition, application, difficulty. Record whether the intervention helped.

### 1.3 Progressive assistance

Demonstration → guided → partial → hinted independent → independent → transfer. Store assistance level. Assisted success is not equal to unassisted competence.

### 1.4 Assessment

Replace `score_summary` token overlap with a rubric (spec §45 starting hypothesis: correctness, coverage, relationships, misconceptions, clarity). Weights are configurable hypotheses.

Problem solving: identify first meaningful error; do not dump the full answer by default.

Use SymPy or equivalent only where deterministic checks are valid; do not over-claim.

### 1.5 Interactive components

Validated schemas and deterministic renderers. No unrestricted execution of model-generated code. Sandbox if generation exists later.

### 1.6 Research document

Maintain a methodology note with real citations. Separate evidence from product hypotheses. Do not classify users into fixed learning styles.

## 2. Knowledge model (Phase 5)

PostgreSQL relational graph first (spec §19). Node/edge types as listed in the spec. AI-generated nodes/edges store provenance, confidence, and user correction. Users can inspect and edit.

Learner state per concept/skill: mastery vs retention, retrieval successes/failures, assisted vs independent vs transfer, uncertainty, misconceptions, prerequisite readiness.

Competence dimensions: recognition, recall, comprehension, application, reasoning, transfer, physical execution. Aggregates must be explainable.

## 3. Event ledger

The full knowledge graph and retention algorithms can wait. The basic event **schema** cannot: it starts in M2 with StudyFlow execution so M2–M4 activities produce evidence M5 can use.

M2 minimum: event schema, method/template versions, assessment attempts, assistance level, active duration.  
M4: confusion/intervention outcomes and TIC.  
M5: graph, learner state, transparent mastery, retention scheduling, method-effectiveness analytics.

Server-authoritative events: start/complete, explanation, confusion, intervention, hint, assessment outcomes, misconception, practice, review, template change, progression.

Include timestamps, method versions, evidence, assistance, provenance. Reconstruct derived state from events. Do not put raw sensitive content in telemetry.

## 4. Mastery and retention

Start with transparent rules. Evaluate BKT as a candidate; spec equations are not production parameters. Do not show uncalibrated probabilities as objective knowledge.

Retention: baseline `R(t)=exp(−Δt/S)` and evaluate FSRS before a proprietary algorithm. Physical/procedural skills may need different schedules than flashcards.

Skipped, abandoned, or failed activities never count as competence (spec §88).

## 5. TIC and method effectiveness

TIC = active time to a defined initial-competence threshold. Optimize only subject to competence and later retention. Begin with descriptive reports.

Method effectiveness: time, before/after, independent performance, delayed retention, assistance, attempts, frustration, transfer, completion. Recommendations state uncertainty and are accept/reject/modify.

## 6. Relationship to six-stage StudyFlows

- Orientation uses diagnostic methods and prerequisite checks.
- Acquisition uses representations, worked examples, confusion handling.
- Later stages consume learner state for gates and review scheduling.
- Internal acquisition/competence/retention services do not appear as alternate user journeys.

## 7. Calendar coupling

Learner state and review due dates become scheduling demand in Phase 6. Intelligence must not silently rewrite the calendar.

## 8. Privacy

Handwriting cloud recognition already leaves the device when fallback runs; keep privacy settings and disclosure (spec §52). Learning events should store evidence references, not full notebook images, unless required for the activity.

## 9. Tests

Prerequisite branch, representation switch, assistance accounting, rubric vs overlap, event integrity, state reconstruction, delayed review, physical-skill non-inference, nonacademic paths, AI provider failure.
