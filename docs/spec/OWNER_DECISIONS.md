# Owner decisions

**Master spec:** [`MASTER_SPEC.md`](MASTER_SPEC.md) (frozen)  
**Addendum:** [`ADDENDUM_001.md`](ADDENDUM_001.md)  
**Authorization:** [`reviews/2026-12-31_PHASE0_INDEPENDENT_REVIEW.md`](reviews/2026-12-31_PHASE0_INDEPENDENT_REVIEW.md) §14  
**Audience:** Nick Wynn

Phase 0 planning direction is approved with amendments. Phase 0 is **not cleared**. Production and external beta are **NO_GO**. Only `WP-P0-CI-01` Stage 1 planning is authorized.

## 1. Specification assumptions — decided

| Item | Decision | Notes |
| --- | --- | --- |
| Scheduling solver | Approve | OR-Tools CP-SAT initial candidate; benchmark + independent validator required |
| Mastery model | Approve | Transparent rules first; evaluate BKT after meaningful assessment data |
| Spaced repetition | Approve | Evaluate FSRS against simpler baselines; do not force flashcard models onto physical/procedural skills |
| Mathematical validation | Approve | Evaluate SymPy; domain-aware validation and resource limits |
| Database | Approve | PostgreSQL first, including relational graphs; pgvector only when justified |
| Architecture | Approve | Modular monolith, worker, existing frontend/native shell |
| Navigation | Approve as hypothesis | Today, Calendar, Learning Paths, Study, Library, Insights; validate by usability testing |
| Pricing | Amend | Calendar `$4.99`/mo and Complete `$8.99`/mo are current monthly hypotheses. Annual `$39.99`/`$79.99`, 14-day Complete trial, and permanent free tier remain hypotheses pending owner confirmation |
| Development governance | Approve | Three-stage packages for substantial changes; lighter process for small copy/visual fixes |
| Initial market | Approve with qualification | College STEM is the marketing beachhead; universal architecture is day-one |

## 2. OD-01 to OD-20 — decided

| ID | Decision | Record |
| --- | --- | --- |
| OD-01 | AMEND | Approve Phase 0 as a planning foundation conditional on the adopted review. Do not declare M0 complete. |
| OD-02 | AMEND | CI first for verification, but immediate containment of exposed production risks must not wait. Sequence expanded in tracker. |
| OD-03 | APPROVE | Immediate session recovery, then secure sessions and revocation before broader beta. |
| OD-04 | AMEND | `localStorage` only as a temporary controlled-remediation exception. Secure session storage before broader beta. Prohibit shared production browser bearer tokens. |
| OD-05 | AMEND | Keep compatibility temporarily; shorten access-token lifetime after refresh/revocation exist. Verify deployed Compose actually propagates TTL (`AUTH_JWT_TTL_HOURS` is not currently passed in `docker-compose.yml`). |
| OD-06 | APPROVE | Disable unauthenticated passwordless account claiming in production. Preserve existing account data. Require authorized recovery. |
| OD-07 | AMEND | Prefer institution-authorized OAuth or permitted PAT. Do not expand session-cookie capture without authorization and security review. |
| OD-08 | APPROVE | Disable unofficial QR/`mobile_verify` unless institutionally authorized. Enforce server-side. |
| OD-09 | AMEND | Local storage for private beta only after a database-and-file recovery drill. Do not enable incomplete S3. |
| OD-10 | AMEND | One verified stable HTTPS production origin. Prefer the custom domain if campus access, certificates, callbacks, and WebView behavior are validated. |
| OD-11 | APPROVE | Keep Capacitor. Require origin restrictions and native bridge security tests. |
| OD-12 | AMEND | Keep `courses` as compatibility facade. Define field authority, institution identity, association consistency, deletion, and rollback. |
| OD-13 | AMEND | Approve six-stage mapping for new compatibility templates. Preserve historical and in-progress run semantics. |
| OD-14 | APPROVE | Targeted remediation is the default for new StudyFlows. Preserve existing user-configured behavior where appropriate. |
| OD-15 | AMEND | Retain Cursor as an adapter only with demonstrated tool, filesystem, network, tenant, and cost boundaries. Does not block CI remediation. |
| OD-16 | APPROVE | Keep the manual calendar. Develop AI scheduling as a parallel flagship after Gate 0B. |
| OD-17 | APPROVE | Keep completion terminology. Grade forecasting requires actual grading data. |
| OD-18 | AMEND | Privacy review, disclosure, retention, and third-party processing safeguards before inviting external users. No unsupported compliance claims. |
| OD-19 | AMEND | Pin compatible runner and Playwright versions, frozen installs, development and production-equivalent bearer coverage. |
| OD-20 | APPROVE | PR #1 may merge separately as a baseline-specific functionality reference after normal review. |

## 3. Contradictions

Unchanged in substance from the original pack; handling is now bound by the decisions above. Canvas cookie/QR, localStorage sessions, course-centered IA, and current StudyFlow sequences remain contradictions until the corresponding packages land or the capability is disabled.

## 4. Still needing owner confirmation

These were **not** finally confirmed by the adopted approval block:

1. Annual prices `$39.99` Calendar and `$79.99` Complete.
2. Permanent free tier scope and limits.
3. 14-day Complete trial duration.
4. Exact production origin (OD-10 requires validation first).
5. Whether any current production Canvas cookie/QR use is institutionally authorized; until then OD-08 disables QR and OD-07 forbids expansion.
6. Independent clearance of the CI-01 Stage 1 **R2** plan before implementation.
7. Whether to adopt proposed [`ADDENDUM_002.md`](ADDENDUM_002.md) first-party AI strategy.

## 5. Authorized next step

Review the CI-01 R2 plan and the proposed AI addendum. Do not implement CI or AI work until separately authorized. Default remains: no expansion of unauthorized Canvas methods.
