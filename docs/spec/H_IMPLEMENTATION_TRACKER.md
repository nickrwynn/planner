# H. Master implementation tracker

**Master spec:** [`MASTER_SPEC.md`](MASTER_SPEC.md) §§75–86, 92–93  
**Governance:** three-stage planning → implementation/verification → evidence (spec recommendation; owner confirmation pending)  
**Rule:** no uncontrolled repository-wide implementation. Each WP is a reviewable change.

Priority: `P0` blocks safe development/beta · `P1` flagship value · `P2` later intelligence/commercial.

## Milestones

| ID | Milestone | Exit |
| --- | --- | --- |
| M0 | Phase 0 foundation | CI green on bearer-capable tests; auth recovery; deploy secrets stable; known P0 risks mitigated or explicitly accepted |
| M1 | Learning Paths | Academic and nonacademic organization without LMS |
| M2 | Six-stage StudyFlows | Create, save, execute, modify, reuse customizable six-stage flows |
| M3 | AI calendar foundation | NL → feasible alternatives → approve → reschedule without manual rebuild |
| M4 | Initial learning | Meaningful acquisition workflow, not only review |
| M5 | Learning intelligence | Recommendations respond to competence, difficulty, retention |
| M6 | Learning + calendar | Shared state feedback loop |
| M7 | UX / integrations | Independent onboarding of core workflows |
| M8 | Commercial readiness | Paying users, entitlements, measured cost |

UX, security, testing, accessibility, and docs continue in every milestone.

## Dependency graph

```
M0 (auth, CI, deploy, storage decision)
 ├─► M1 Learning Paths
 │     └─► M2 Six-stage StudyFlows ─► M4 Initial learning ─► M5 Intelligence
 └─► M3 AI calendar
M2 + M3 ─► M6 integration
M1–M6 ─► M7 UX/integrations (incremental earlier)
M0 + measured usage ─► M8 commercial
```

## Work packages

Each package lists the spec §85 fields in compact form. File lists are expected areas, not exclusive.

### WP-P0-CI-01 — Restore CI signal
- **Priority:** P0 · **Milestone:** M0 · **Depends:** none
- **Objective:** Make `api_tests` import `app`; make e2e install browsers on current GitHub runners; stop treating AUTH_MODE=dev as the only e2e path.
- **Scope:** CI workflow, pytest pythonpath or `python -m pytest`, Playwright pin/runner OS, add a bearer e2e job or convert e2e.
- **Exclusions:** feature work
- **Requirements:** SF-TST-001, SF-GOV-001, SF-SEC-001
- **Acceptance:** `api_tests` runs the suite; e2e executes Playwright; at least one CI path uses bearer auth
- **Tests:** CI itself
- **Rollback:** revert workflow
- **Evidence:** green CI URL on the fix SHA

### WP-P0-AUTH-01 — Session recovery for Invalid bearer token
- **Priority:** P0 · **Depends:** WP-P0-CI-01 preferred
- **Objective:** Signed-in chrome cannot persist after 401; users see sign-in guidance.
- **Scope:** boot `/auth/me`, central 401 handler, clear storage, replace raw `Invalid bearer token` copy
- **Exclusions:** full refresh-token redesign if owner splits packages
- **Requirements:** SF-SEC-001, SF-SEC-002
- **Files:** `apps/web/lib/api.ts`, `auth.ts`, `app-shell.tsx`, dashboard, Canvas panel
- **Acceptance:** expired/wrong-signature token returns user to login; Canvas panel does not show raw bearer errors
- **Tests:** bearer unit + e2e expired token
- **Security:** reduces stuck-session confusion; XSS still a follow-on
- **Rollback:** revert client auth handling

### WP-P0-AUTH-02 — Stable secrets, claim lockdown, token lifetime
- **Priority:** P0 · **Depends:** WP-P0-AUTH-01
- **Objective:** Deploys do not invalidate all sessions; passwordless claim cannot take arbitrary accounts; plan refresh/revoke.
- **Scope:** Lightsail/.env secret reuse; disable or tightly gate register-claim; document TTL; optional refresh tokens if approved
- **Requirements:** SF-SEC-002, SF-OPS-001
- **Acceptance:** redeploy keeps JWT secret; register cannot claim a populated user; claim path covered by negative tests
- **Security:** high

### WP-P0-OPS-01 — Deploy completeness and private data ports
- **Priority:** P0 · **Depends:** none (can parallel AUTH)
- **Objective:** Reproducible single-node deploy; Postgres/Redis not published in production profile; missing `infra/aws/user-data.sh` restored or script rewritten.
- **Requirements:** SF-SEC-003, SF-OPS-001
- **Acceptance:** clean clone can follow the documented deploy path; prod compose does not publish 5432/6379; one documented public origin
- **Rollback:** previous compose/script

### WP-P0-STO-01 — Storage decision
- **Priority:** P0 for any S3 use; P1 if remaining on local disk with backups
- **Objective:** Either complete S3 (boto3, content GET, delete, restore) or explicitly keep local disk and backup it.
- **Requirements:** SF-OPS-001
- **Acceptance:** authenticated read/upload/delete/recovery verified for the chosen backend

### WP-P0-SEC-01 — Canvas credential policy and AEAD
- **Priority:** P0 review / P1 implement · **Depends:** owner decision on cookie/QR
- **Objective:** Review session-cookie and QR/`mobile_verify`; prefer OAuth; replace custom crypto with standard AEAD.
- **Requirements:** SF-CAN-001, SF-SEC-003
- **Exclusions:** expanding unofficial auth
- **Acceptance:** written policy; encryption migration plan that can decrypt existing rows

### WP-P1-LP-01 — Learning Path domain
- **Priority:** P1 · **Milestone:** M1 · **Depends:** M0 recommended
- **Objective:** Paths, course backfill, nonacademic create, ownership APIs
- **Requirements:** SF-LP-*, SF-PRD-001, SF-DAT-001
- **Migration:** [`D_LEARNING_PATH_MIGRATION.md`](D_LEARNING_PATH_MIGRATION.md)
- **Acceptance:** existing courses intact; “Learn Piano” without Canvas

### WP-P1-SF-01 — Method registry and six-stage templates
- **Priority:** P1 · **Milestone:** M2 · **Depends:** WP-P1-LP-01
- **Requirements:** SF-STG-001, SF-REG-*, SF-BLD-006
- **Acceptance:** server templates with six stages; existing actions registered

### WP-P1-SF-02 — Builder, execution, gates, migration
- **Priority:** P1 · **Depends:** WP-P1-SF-01
- **Requirements:** SF-BLD-001 … SF-BLD-005, SF-GAT-001, SF-UX-004, SF-DAT-002
- **Acceptance:** customize, save, execute, resume; migrate current StudyFlows; accessible non-drag edit

### WP-P1-CAL-01 — Scheduling domain and solver
- **Priority:** P1 · **Milestone:** M3 · **Depends:** M0; LP optional
- **Requirements:** SF-CAL-006 … SF-CAL-012
- **Acceptance:** solver+validator tests without LLM; task vs session

### WP-P1-CAL-02 — NL alternatives, approval, reschedule scopes
- **Priority:** P1 · **Depends:** WP-P1-CAL-01
- **Requirements:** SF-CAL-001 … SF-CAL-005, SF-CAL-015, SF-PRD-002
- **Acceptance:** spec §28 examples produce inspectable alternatives; insertion/local/partial/full regen

### WP-P1-LRN-01 — Initial learning methods
- **Priority:** P1 · **Milestone:** M4 · **Depends:** WP-P1-SF-02
- **Requirements:** SF-LRN-*, SF-AI-005, SF-PRD-004
- **Acceptance:** confusion control, prerequisite branch, rubric scoring, assistance levels

### WP-P2-INT-01 — Event ledger, learner state, retention
- **Priority:** P2 · **Milestone:** M5 · **Depends:** M2, M4
- **Requirements:** SF-KG-*, SF-LS-*, SF-EV-*, SF-MS-*, SF-RET-*

### WP-P2-INT-02 — Learning-aware scheduling
- **Priority:** P2 · **Milestone:** M6 · **Depends:** M3, M5
- **Requirements:** SF-CAL-014, SF-CAL-011

### WP-P2-UX-01 — Dashboard, nav, workspace
- **Priority:** P1 after M1 starts · **Milestone:** M7
- **Requirements:** SF-UX-001 … SF-UX-003
- **Note:** navigation labels need owner confirmation

### WP-P2-INTG-01 — Canvas/syllabus/calendars/offline notes
- **Priority:** P2 · **Depends:** owner Canvas policy, M1
- **Requirements:** SF-CAN-*, SF-SYL-001, SF-CAL-013, SF-UX-005

### WP-P2-COM-01 — Billing, entitlements, privacy ops
- **Priority:** P2 · **Milestone:** M8
- **Requirements:** SF-COM-001, SF-SEC-005, SF-AI-002

## Suggested first packages (pending owner approval)

1. WP-P0-CI-01  
2. WP-P0-AUTH-01  
3. WP-P0-AUTH-02  
4. WP-P0-OPS-01  
5. WP-P1-LP-01 (after M0 decisions)

See [`OWNER_DECISIONS.md`](OWNER_DECISIONS.md).

## Verification requirements

No WP is done without recorded test evidence (spec §86). Do not claim unexecuted tests passed. Production-mode auth tests are required before beta expansion (spec §89).
