# WP-P2-INT-01 Stage 1 plan — Graph, learner state, retention, method analytics

**Depends:** M2, M4 (tracker). Those packages are not on `main` yet. This package implements against current `main` plus this track’s calendar work: a minimal server-authoritative `learning_events` table is added so learner state can be reconstructed without waiting. When M2 lands, events remain additive.  
**Requirements:** SF-KG-001, SF-KG-002, SF-LS-001, SF-MS-001, SF-RET-001, SF-ME-001, SF-PRD-004

## In scope

- PostgreSQL relational knowledge/skill graph (nodes + edges).
- AI-generated nodes/edges store provenance, confidence, and user correction.
- Learner state distinguishes mastery vs retention; competence dimensions.
- Transparent mastery rules. BKT is not used as a production parameter. Uncalibrated probabilities are not shown as objective knowledge.
- Retention baseline `R(t)=exp(−Δt/S)` with a documented FSRS evaluation note. Physical/procedural skills use a separate practice interval.
- Method effectiveness descriptive analytics with uncertainty; no unsupported causal claims.
- Skipped/abandoned/failed events never count as competence.
- Ownership checks.

## Out of scope

- Six-stage builder (SF track), calendar writes, Canvas cookie/QR, billing.

## File allowlist

- `docs/spec/wp/WP-P2-INT-01_*`
- `apps/api/alembic/versions/0027_learning_intelligence.py`
- `apps/api/app/models/learning.py`
- `apps/api/app/db/base.py`
- `apps/api/app/learning/**`
- `apps/api/app/schemas/learning.py`
- `apps/api/app/services/learning.py`
- `apps/api/app/api/routes/learning.py`
- `apps/api/app/main.py`
- `apps/api/tests/test_learning_intelligence.py`
- `docs/api/README.md`

## Rollback

Downgrade `0027`.
