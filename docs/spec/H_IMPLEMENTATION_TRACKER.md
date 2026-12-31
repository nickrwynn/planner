# H. Master implementation tracker

**Master spec:** [`MASTER_SPEC.md`](MASTER_SPEC.md) §§75–86, 92–93  
**Amendments:** [`ADDENDUM_001.md`](ADDENDUM_001.md)  
**Adopted AI strategy:** [`ADDENDUM_002.md`](ADDENDUM_002.md) (OD-21). SFAI-001…012 are approved requirements. Adoption is not implementation authorization.  
**Governance:** three-stage planning → implementation/verification → evidence for substantial changes  
**Authorization now:** CI-01 Stage 1 R2 cleared at `8cb2c0b`. Stage 2 implementation is authorized in a separate PR. Phase 0 is OPEN. Production is NO_GO.

Priority: `P0` blocks safe development/beta · `P1` flagship value · `P2` later intelligence/commercial.

## Gates

| Gate | Exit |
| --- | --- |
| Gate 0A | Required CI jobs execute and pass; harness and commit evidence reliable |
| Gate 0B | Critical auth, authz, deploy, storage, and integration boundaries resolved **or** affected capabilities disabled |
| Gate 0C | Secure sessions, recovery, privacy safeguards, AI isolation, abuse controls, monitoring verified |

M0 / Phase 0 completion requires Gate 0C, not merely green CI. Isolated feature development with synthetic data may start after Gate 0B.

## Milestones

| ID | Milestone | Exit |
| --- | --- | --- |
| M0 | Secure foundation | Gates 0A–0C |
| M1 | Learning Paths | Academic and nonacademic organization without LMS |
| M2 | Six-stage StudyFlows | Create, save, execute, modify, reuse customizable six-stage flows; basic learning events captured |
| M3 | AI calendar foundation | NL → feasible alternatives → approve → scoped reschedule |
| M4 | Initial learning | Acquisition workflow; confusion/TIC evidence |
| M5 | Learning intelligence | Graph, learner state, retention, method analytics |
| M6a | Basic learning + calendar | Stage/session demand after M2 and M3 |
| M6b | Mastery-aware scheduling | Additionally depends on M5 |
| M7 | UX / integrations | Independent onboarding of core workflows |
| M8 | Commercial readiness | Paying users, entitlements, measured cost |

## Dependency graph

```
Gate 0A (CI)
  -> Gate 0B (authz, deploy, storage, integrations; disable if unfixed)
  -> Gate 0C (sessions, privacy, AI isolation, abuse, monitoring)
Gate 0B -> M1 Learning Paths -> M2 Six-stage + event schema -> M4 -> M5
Gate 0B -> M3 AI calendar (parallel with M1/M2 after 0B)
M2 + M3 -> M6a basic integration
M6a + M5 -> M6b mastery/retention-aware scheduling
M1–M6 -> M7 (incremental earlier)
Gate 0C + measured usage -> M8
```

**M6 correction:** the previous tracker said both “M2 + M3 → M6” and “WP-P2-INT-02 depends on M3, M5”. Those are different scopes. Basic integration is M6a (M2+M3). Mastery/retention-aware scheduling is M6b (M6a+M5).

## ID reconciliation

| Review name | Tracker ID | Notes |
| --- | --- | --- |
| Immediate containment review | `WP-P0-CONTAIN-01` | New; assessment only |
| WP-P0-CI-01 | `WP-P0-CI-01` | Unchanged |
| WP-P0-AUTH-01 | `WP-P0-AUTH-01` | Unchanged |
| WP-P0-AUTH-02A | `WP-P0-AUTH-02A` | Split from retired `WP-P0-AUTH-02` |
| WP-P0-OPS-01 | `WP-P0-OPS-01` | Expanded acceptance |
| WP-P0-OPS-02 | `WP-P0-OPS-02` | Split from retired `WP-P0-AUTH-02`; absorbs secret stability formerly in AUTH-02 |
| WP-P0-STO-01 | `WP-P0-STO-01` | Now local-disk durability + restore; S3 remains disabled |
| WP-P0-SEC-01 | `WP-P0-SEC-01` | Adds outbound request validation |
| WP-P0-SEC-02 | `WP-P0-SEC-02` | New |
| WP-P0-AI-01 | `WP-P0-AI-01` | New |
| WP-P0-AUTH-03 | `WP-P0-AUTH-03` | Split from retired `WP-P0-AUTH-02` |
| WP-P0-REL-01 | `WP-P0-REL-01` | New |
| WP-P1-LP-01 | `WP-P1-LP-01` | NL create moved to `WP-P1-LP-02` |
| WP-P1-SF-01 | `WP-P1-SF-01` | Includes M2 event schema |
| WP-P1-CAL-01 | `WP-P1-CAL-01` | Unchanged id |

Retired: `WP-P0-AUTH-02` (do not reopen; work lives in AUTH-02A, OPS-02, AUTH-03).

Later packages retained: `WP-P1-SF-02`, `WP-P1-CAL-02`, `WP-P1-LRN-01`, `WP-P2-INT-01`, `WP-P2-INT-02A` (basic), `WP-P2-INT-02B` (mastery-aware), `WP-P2-UX-01`, `WP-P2-INTG-01`, `WP-P2-COM-01`, `WP-P1-LP-02`.

## Authorized sequence (0–13)

Hard dependencies are listed. After Gate 0A, AUTH/OPS/STO **planning** may overlap; implementation of later P0 packages still needs CI evidence.

| Order | ID | Hard depends | Gate | Safe parallel |
| --- | --- | --- | --- | --- |
| 0 | WP-P0-CONTAIN-01 | none | before/alongside 0A | assessment only; may restrict live capabilities |
| 1 | WP-P0-CI-01 | CONTAIN-01 started | Gate 0A | Stage 2 implementation authorized in a separate PR |
| 2 | WP-P0-AUTH-01 | CI-01 | 0B | planning with OPS/STO |
| 3 | WP-P0-AUTH-02A | AUTH-01 | 0B | planning with OPS-02 |
| 4 | WP-P0-OPS-01 | CI-01 | 0B | planning with AUTH |
| 5 | WP-P0-OPS-02 | OPS-01 preferred | 0B | after CI |
| 6 | WP-P0-STO-01 | CI-01 | 0B | with OPS |
| 7 | WP-P0-SEC-01 | AUTH-02A, OPS-02 | 0B | after keys exist |
| 8 | WP-P0-SEC-02 | CI-01, AUTH-01 | 0B/0C | with AI-01 planning |
| 9 | WP-P0-AI-01 | CI-01 | 0C | with SEC-02 |
| 10 | WP-P0-AUTH-03 | AUTH-01, AUTH-02A, OPS-02 | 0C | after key separation |
| 11 | WP-P0-REL-01 | all P0 above | Gate 0C / M0 | none |
| 12 | WP-P1-LP-01 | Gate 0B | M1 | synthetic data only until 0C for external users |
| 13A | WP-P1-SF-01 | LP-01 | M2 | parallel with 13B |
| 13B | WP-P1-CAL-01 | Gate 0B | M3 | parallel with 13A; LP optional |

## Work packages

### WP-P0-CONTAIN-01 — Immediate production-risk containment assessment
- **Scope:** Determine whether live Postgres/Redis, secrets, Canvas cookie/QR, or claimable accounts are exposed. Restrict or disable affected production capabilities if exposure is real.
- **Exclusions:** feature work; full deploy rewrite
- **Requirements:** SF-PRD-005, SF-SEC-003, SF-OPS-001
- **Acceptance:** written exposure assessment; containment actions or explicit “not exposed” evidence without secret values

### WP-P0-CI-01 — CI restoration and bearer test harness
- **Status:** Stage 1 R2 cleared at `8cb2c0b`. Stage 2 implementation authorized in a separate PR. This documentation PR does not implement it. Gate 0A remains open until Stage 2 evidence exists.
- **Plan:** [`wp/WP-P0-CI-01_STAGE1_PLAN.md`](wp/WP-P0-CI-01_STAGE1_PLAN.md) (R2, including the later rewrite-specific routes-manifest check).
- **Requirements:** SF-TST-001, SF-GOV-001, SF-SEC-001
- **Acceptance:** Gate 0A criteria in the Stage 1 plan

### WP-P0-AUTH-01 — Session validation and recovery
- **Depends:** CI-01
- **Scope:** boot `/auth/me`; distinguish invalid session vs network failure; no raw bearer errors; Canvas 401 must not always destroy the StudyFlows session
- **Requirements:** SF-SEC-001
- **Acceptance:** expired/invalid/missing token, deleted user, offline startup, concurrent 401s, stale responses after new login

### WP-P0-AUTH-02A — Account-claim lockdown and token-purpose validation
- **Depends:** AUTH-01
- **Scope:** disable production passwordless claim; preserve account data; require access-token purpose; reject OAuth-state tokens at API endpoints; single-use OAuth state
- **Requirements:** SF-SEC-002
- **Acceptance:** negative claim tests; OAuth-state token rejected as bearer

### WP-P0-OPS-01 — Private infrastructure, reproducible deployment, canonical origin
- **Depends:** CI-01
- **Requirements:** SF-SEC-003, SF-OPS-001
- **Acceptance:** clean init and redeploy; private DB/Redis; authenticated DB; one HTTPS origin; SSH host verification; health checks fail the deploy; rollback verified. Selected production origin is `mystudyflow.app` after TAMU unblock and validation of certificates, API routing, OAuth callbacks, and TestFlight. Until then keep sslip.io and the TestFlight `mystudyflow.app` guard.

### WP-P0-OPS-02 — Stable secrets, separated keys, credential migration
- **Depends:** OPS-01 preferred
- **Requirements:** SF-SEC-002, SF-OPS-001
- **Acceptance:** redeploy does not rotate JWT secret; access/OAuth/encryption keys separated; existing Canvas/Google credentials remain readable after migration

### WP-P0-STO-01 — Local storage durability and restore verification
- **Depends:** CI-01
- **Requirements:** SF-OPS-001
- **Acceptance:** DB+file backup restore drill. S3 stays disabled.

### WP-P0-SEC-01 — Canvas authorization, credential security, outbound validation
- **Depends:** AUTH-02A, OPS-02
- **Requirements:** SF-CAN-001, SF-SEC-003
- **Acceptance:** cookie capture and QR/`mobile_verify` stay as-is and unexpanded while TAMU authorization is unknown; if unauthorized, QR is disabled server-side; HTTPS allowlist; no off-origin credential forwarding; AEAD migration plan. Unresolved Canvas authorization remains a Gate 0C blocker.

### WP-P0-SEC-02 — Rate limiting, abuse prevention, browser/native security
- **Depends:** CI-01, AUTH-01
- **Requirements:** SF-SEC-003, SF-SEC-005
- **Acceptance:** validated identities; fail-closed auth/AI limits; no production shared bearer fallbacks; native bridge tests

### WP-P0-AI-01 — AI isolation and cost controls
- **Depends:** CI-01
- **Requirements:** SF-SEC-004, SF-AI-001, SF-AI-003
- **Acceptance:** demonstrated filesystem/tool/network/tenant/cost boundaries, or Cursor disabled for untrusted uploads
- **Approved SFAI mapping:** SFAI-001 security boundaries and early usage ledger; SFAI-002 synthetic eval design only. No model training in this package. Adoption of ADDENDUM_002 does not authorize AI-01 implementation.

### WP-P0-AUTH-03 — Secure session lifecycle
- **Depends:** AUTH-01, AUTH-02A, OPS-02
- **Requirements:** SF-SEC-002
- **Acceptance:** refresh rotation, revocation, shortened access TTL after deploy config propagates TTL; secure storage before Gate 0C

### WP-P0-REL-01 — Foundation and release-readiness verification
- **Depends:** all P0 packages above
- **Requirements:** SF-GOV-001, SF-TST-001, SF-OPS-002
- **Acceptance:** independent evidence pack for Gates 0A–0C

### WP-P1-LP-01 — Learning Path schema and migration
- **Depends:** Gate 0B
- **Requirements:** SF-LP-001…004, SF-LP-006, SF-PRD-001, SF-DAT-001, SF-CAN-002
- **Exclusions:** NL curriculum generation (`WP-P1-LP-02`)
- **Acceptance:** [`D_LEARNING_PATH_MIGRATION.md`](D_LEARNING_PATH_MIGRATION.md)

### WP-P1-LP-02 — Natural-language Learning Path creation
- **Depends:** LP-01
- **Requirements:** SF-LP-005

### WP-P1-SF-01 — Method registry, six-stage templates, M2 event schema
- **Depends:** LP-01
- **Requirements:** SF-STG-001, SF-STG-002, SF-REG-001, SF-REG-002, SF-BLD-006, SF-EV-001

### WP-P1-SF-02 — Builder, execution, gates, legacy migration
- **Depends:** SF-01
- **Requirements:** SF-BLD-001…005, SF-BLD-007, SF-CTL-001, SF-GAT-001, SF-UX-004, SF-DAT-002, SF-PRD-003

### WP-P1-CAL-01 — Scheduling domain, solver, validator
- **Depends:** Gate 0B
- **Requirements:** SF-CAL-006…012

### WP-P1-CAL-02 — NL alternatives, approval, scoped reschedule
- **Depends:** CAL-01
- **Requirements:** SF-CAL-001…005, SF-CAL-015, SF-PRD-002
- **Approved SFAI mapping:** SFAI-004/005 intent fixtures and narrow intent model. Not a dependency of CAL-01.

### WP-P1-LRN-01 — Initial learning methods
- **Depends:** SF-02
- **Requirements:** SF-LRN-001…008, SF-AI-004, SF-AI-005, SF-PRD-004, SF-TIC-001

### WP-P2-INT-01 — Graph, learner state, retention, method analytics
- **Depends:** M2, M4
- **Requirements:** SF-KG-001, SF-KG-002, SF-LS-001, SF-MS-001, SF-RET-001, SF-ME-001

### WP-P2-INT-02A — Basic learning-to-calendar integration
- **Depends:** M2, M3
- **Requirements:** SF-CAL-014

### WP-P2-INT-02B — Mastery- and retention-aware scheduling
- **Depends:** INT-02A, M5
- **Requirements:** SF-CAL-011, SF-CAL-014

### WP-P2-UX-01 — Dashboard, nav, workspace, accessibility
- **Depends:** M1 started
- **Requirements:** SF-UX-001, SF-UX-002, SF-UX-003, SF-UX-006

### WP-P2-INTG-01 — Canvas/syllabus/calendars/notes
- **Depends:** SEC-01, M1
- **Requirements:** SF-CAN-001, SF-SYL-001, SF-CAL-013, SF-UX-005, SF-GRD-001, SF-RES-001, SF-SRC-001

### WP-P2-COM-01 — Billing, entitlements, usage accounting
- **Depends:** Gate 0C, measured cost
- **Requirements:** SF-COM-001, SF-AI-002
- **Note:** monthly `$4.99`/`$8.99`, annual `$39.99`/`$79.99`, permanent limited free tier with tight AI caps, and 14-day Complete trial are approved in ADDENDUM_001. Exact free-tier AI cap numbers remain unspecified. Billing implementation remains this package.

## Approved SFAI requirements

SFAI-001…012 are approved by OD-21 / ADDENDUM_002. They are not implemented. No SFAI work is authorized inside CI-01.

| ID | Tracker attachment |
| --- | --- |
| SFAI-001 | WP-P0-AI-01 |
| SFAI-002 | WP-P0-AI-01 design; synthetic data only |
| SFAI-003 | after AI-01 boundaries |
| SFAI-004 | WP-P1-CAL-02; does not block CAL-01 |
| SFAI-005 | WP-P1-CAL-02 |
| SFAI-006 | M2 events; WP-P2-INT-02B |
| SFAI-007 | later search work; pgvector only if justified |
| SFAI-008 | M2/M4 evidence; WP-P1-LRN-01 |
| SFAI-009 | WP-P1-LRN-01 after eval |
| SFAI-010 | WP-P1-LRN-01 |
| SFAI-011 | after benchmarks |
| SFAI-012 | starts with AI-01 usage ledger; billing remains M8 |

## Cross-cutting controls

| Control | Requirements | Owner |
| --- | --- | --- |
| XC-GOV | SF-GOV-001, SF-GOV-002, SF-DEF-001, SF-ARC-001, SF-API-001, SF-PRD-006 | Every WP; REL-01 verifies |
| XC-SEC | SF-PRD-005 | CONTAIN-01 through REL-01 |
| XC-A11Y | SF-UX-006, SF-BLD-003 | Any user-facing WP |
| XC-OBS | SF-OPS-002 | REL-01 and later ops |

## Verification

No WP is done without recorded test evidence. Do not claim unexecuted tests passed. Do not mark requirements implemented because they appear in architecture docs. Full mapping: [`B_PRD_TRACEABILITY.md`](B_PRD_TRACEABILITY.md).
