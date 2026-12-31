# WP-P0-REL-01 Stage 1 plan

**Status:** Evidence pack only. Gate 0A, Gate 0B, Gate 0C, and M0 stay OPEN.  
**Depends:** all P0 packages  
**Requirements:** SF-GOV-001, SF-TST-001, SF-OPS-002

This package records independent verification status. It does not declare Phase 0 complete and does not authorize production.

## 1. Scope

- Collect Stage 3 evidence pointers for P0 packages.
- Record which gates remain open and why.
- Record owner-only production steps.
- Do not mark unexecuted tests passed.
- Do not merge or deploy.

## 2. File allowlist

- `docs/spec/wp/WP-P0-REL-01_STAGE1_PLAN.md`
- `docs/spec/wp/WP-P0-REL-01_STAGE3_EVIDENCE.md`
- `docs/spec/wp/WP-P0-REL-01_OWNER_RUNBOOK.md`
- `apps/api/tests/test_rel_evidence.py`

## 3. Tests

| ID | Case | Expected |
| --- | --- | --- |
| T-GOV-010 | REL evidence states gates OPEN and production NO_GO | pass |
| T-GOV-011 | REL evidence does not claim M0 complete | pass |

## 4. Rollback

Revert the evidence docs. No runtime change.
