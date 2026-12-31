# Addendum 001 — Phase 0 planning amendments

**Status:** Owner-adopted 2026-12-31  
**Frozen baseline spec:** [`MASTER_SPEC.md`](MASTER_SPEC.md) (do not edit)  
**Authorization:** [`reviews/2026-12-31_PHASE0_INDEPENDENT_REVIEW.md`](reviews/2026-12-31_PHASE0_INDEPENDENT_REVIEW.md) §14  
**Reviewed documentation head:** `ffd9b911b8d1dab12c6ca5ed04064b9df715cf60`  
**Pinned code baseline:** `9d023630edc930d7c36efb27ffe8c121306d8e6e`

This addendum records approved amendments. It does not rewrite the frozen master specification. Where this addendum and `MASTER_SPEC.md` differ, the addendum is the later owner decision for planning and work packages.

## 1. Disposition

| Item | Decision |
| --- | --- |
| Phase 0 product direction | APPROVED |
| Phase 0 technical architecture | APPROVED WITH AMENDMENTS |
| Phase 0 completion | NOT CLEARED |
| WP-P0-CI-01 Stage 1 planning | AUTHORIZED |
| WP-P0-CI-01 implementation | NOT AUTHORIZED until Stage 1 plan is independently reviewed |
| External beta and commercial production | NO_GO |
| Feature development beyond approved WP scope | NOT AUTHORIZED |

Do not modify production infrastructure, deploy new application versions, merge implementation PRs, or proceed beyond an approved work-package scope without authorization.

## 2. Product and architecture decisions

1. Universal Learning Paths. An academic course is a specialized Learning Path, not a prerequisite for using StudyFlows.
2. Preserve the six-stage user-facing StudyFlow framework and drag-and-drop method customization.
3. Preserve the AI calendar as a flagship capability, including natural-language intent, multiple schedule alternatives, and scoped rescheduling.
4. Approve OR-Tools CP-SAT as the initial solver candidate, subject to benchmark evaluation and independent validation.
5. Approve rules-first mastery estimation; evaluate BKT when sufficient evidence exists.
6. Approve evaluation of FSRS for applicable retention tasks.
7. Approve evaluation of SymPy and deterministic validation.
8. Retain PostgreSQL and the modular monolith. Evaluate pgvector only when justified.
9. Retain Capacitor; do not undertake an unnecessary native rewrite.
10. Approve proposed navigation as a usability hypothesis.
11. Adopt three-stage work-package governance for substantial changes.
12. Initial marketing beachhead: college STEM students, while maintaining universal product architecture from the beginning. StudyFlows is a universal application marketed first to students, not an academic application to be generalized later.

## 3. Commercial amendment

The frozen spec §71 Plus/Pro prices (`$7.99` / `$14.99`) are superseded as the current pricing hypotheses.

| Plan | Monthly hypothesis | Annual hypothesis |
| --- | --- | --- |
| Free | `$0` | `$0` |
| StudyFlows Calendar | `$4.99` | `$39.99` |
| StudyFlows Complete | `$8.99` | `$79.99` |

- Monthly prices `$4.99` and `$8.99` are the owner's latest proposed pricing direction.
- A 14-day Complete trial, a permanent free tier, and the annual prices `$39.99` / `$79.99` remain **hypotheses pending owner confirmation** and cost/retention data.
- Do not finalize pricing, payment-provider integration, platform fees, or usage allowances without owner approval.
- Introduce cost and usage accounting early enough to validate these prices.

## 4. Required planning-pack amendments

Section 14.5 A–F of the adopted review are applied in:

- A audit corrections and SEC-NEW-01…07
- B complete requirement-to-package-to-test mapping
- C trust boundaries and authorization
- D Learning Path consistency contract
- E StudyFlow identities, legacy runs, M2 event capture
- F Find-a-spot semantics, solver outcomes, validator scope, M6 split
- G earlier evidence collection
- H revised sequence, gates 0A/0B/0C, reconciled WP IDs
- I expanded security plan
- J production-equivalent tests and verified recovery
- OWNER_DECISIONS OD-01…OD-20 as decided

## 5. Gates

| Gate | Meaning |
| --- | --- |
| Gate 0A | Development verification ready: required CI jobs execute and pass; test harness and commit evidence are reliable |
| Gate 0B | Secure feature-development foundation: critical auth, authz, deployment, storage, and integration boundaries resolved or the affected capabilities disabled |
| Gate 0C | External beta ready: secure sessions, tested recovery, privacy safeguards, AI isolation, abuse controls, and operational monitoring verified |

After Gate 0B, isolated feature development with synthetic test data may proceed while remaining Gate 0C work continues. Gate 0C is required before expanding access to real users. An unresolved critical security exposure is not an acceptable ordinary beta limitation; disable the affected functionality if remediation is incomplete.

## 6. Implementation authorization now

Only Stage 1 planning for `WP-P0-CI-01` is authorized. See [`wp/WP-P0-CI-01_STAGE1_PLAN.md`](wp/WP-P0-CI-01_STAGE1_PLAN.md).

Phase 0 remains OPEN. Production remains NO_GO.
