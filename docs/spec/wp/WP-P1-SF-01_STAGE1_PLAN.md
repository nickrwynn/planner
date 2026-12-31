# WP-P1-SF-01 Stage 1 plan — Method registry, six-stage templates, M2 event schema

**Depends:** WP-P1-LP-01  
**Requirements:** SF-STG-001, SF-STG-002, SF-REG-001, SF-REG-002, SF-BLD-006, SF-EV-001

## Scope

- Persist a versioned method registry wrapping existing actions (read aloud, ask, sample problem, summarize, hide-recall, flashcards, quiz).
- Six ordered stages as the only user-facing lifecycle.
- Default templates for the listed subject families.
- Server-persisted template configuration.
- M2 learning-event schema: method/template versions, assessment attempts, assistance level, active duration.
- Methods may appear in multiple stages. Duplicate method instances are allowed.

## Exclusions

Visual builder, execution engine, gates, legacy run migration (WP-P1-SF-02). NL template proposal (SF-02). Knowledge graph (M5).

## File allowlist

- `docs/spec/wp/WP-P1-SF-01_*`
- `apps/api/app/models/study_method.py`, `study_template.py`, `learning_event.py`
- `apps/api/app/db/base.py`, `main.py`
- `apps/api/app/services/study_registry.py`
- `apps/api/app/api/routes/study_registry.py`
- `apps/api/alembic/versions/0030_study_registry_events.py`
- `apps/api/tests/test_study_registry.py`
- `apps/web/app/study/templates/page.tsx`, `AppNav.tsx`

## Tests

Six-stage order, method multi-stage support, default templates, server persistence, event write with assistance and duration, ownership.

## Rollback

Downgrade `0030`. Existing course StudyFlows remain unchanged.
