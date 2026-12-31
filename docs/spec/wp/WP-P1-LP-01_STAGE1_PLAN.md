# WP-P1-LP-01 Stage 1 plan — Learning Path schema and migration

**Depends:** Gate 0B in the tracker. Implement against current `main` plus WP-P0-AI-01 if that package is still unmerged. Synthetic data only.  
**Requirements:** SF-LP-001…004, SF-LP-006, SF-PRD-001, SF-DAT-001, SF-CAN-002  
**Exclusions:** NL curriculum generation (`WP-P1-LP-02`), six-stage builder, AI calendar, Canvas OAuth rewrite, Canvas cookie/QR expansion.

## Scope

- Add `learning_paths` as the generalized organizing entity.
- Keep `courses` as the academic compatibility facade (OD-12).
- Backfill one academic path per existing course; idempotent.
- Allow creating a nonacademic path with no course and no Canvas (`Learn Piano`).
- Dual-write course facade fields in the same transaction.
- Canvas sync creates or updates the path association without expanding cookie/QR.
- Archive the academic path on course deletion; do not silently destroy notes, resources, or history.
- Ownership checks on path APIs.
- Minimal Learning Paths UI so a user can create and open a path. Courses remain reachable.

## File allowlist

- `docs/spec/wp/WP-P1-LP-01_*`
- `apps/api/app/models/learning_path.py` (new)
- `apps/api/app/models/course.py`, `resource.py`, `notebook.py`, `study_flow.py` (association columns only)
- `apps/api/app/db/base.py`
- `apps/api/app/schemas/learning_path.py` (new)
- `apps/api/app/services/learning_paths.py` (new)
- `apps/api/app/services/courses.py`, `canvas_sync.py`
- `apps/api/app/api/routes/learning_paths.py` (new), `courses.py`
- `apps/api/app/main.py`
- `apps/api/alembic/versions/0027_learning_paths.py` (new)
- `apps/api/tests/test_learning_paths.py` (new)
- `apps/web/app/paths/**`, `apps/web/components/AppNav.tsx`, `apps/web/lib/types.ts`

## Tests

| ID | Case |
| --- | --- |
| T-LP-001 | Create nonacademic path with no course |
| T-LP-002 | Manual course creates academic path facade |
| T-LP-003 | Canvas upsert associates a path; cookie/QR unchanged |
| T-LP-004 | Path stores objectives and weekly budget |
| T-LP-006 | Path create does not enroll or purchase |
| T-LP-OWN | Cross-user path access denied |
| T-LP-DEL | Course delete archives path and keeps the path row |
| T-LP-BF | Backfill helper is idempotent |

## Rollback

Downgrade `0027` only if no nonacademic paths must be preserved; otherwise leave additive tables and revert application code.
