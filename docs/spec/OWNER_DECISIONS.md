# Owner decisions

**Master spec:** [`MASTER_SPEC.md`](MASTER_SPEC.md) (frozen)  
**Addenda:** [`ADDENDUM_001.md`](ADDENDUM_001.md), [`ADDENDUM_002.md`](ADDENDUM_002.md)  
**Authorization:** [`reviews/2026-12-31_PHASE0_INDEPENDENT_REVIEW.md`](reviews/2026-12-31_PHASE0_INDEPENDENT_REVIEW.md) §14  
**Later owner decisions:** 2026-12-31, recorded below  
**Audience:** Nick Wynn

Phase 0 planning direction is approved with amendments. Phase 0 is **not cleared**. Production and external beta are **NO_GO**. `WP-P0-CI-01` Stage 1 R2 is cleared; Stage 2 implementation is authorized in a separate PR, not this documentation PR.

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
| Pricing | Approve | Calendar `$4.99`/mo and `$39.99`/yr; Complete `$8.99`/mo and `$79.99`/yr. Permanent free tier approved, limited, with tight AI caps. 14-day Complete trial approved. Exact free-tier AI cap numbers remain unspecified |
| Development governance | Approve | Three-stage packages for substantial changes; lighter process for small copy/visual fixes |
| Initial market | Approve with qualification | College STEM is the marketing beachhead; universal architecture is day-one |
| First-party AI | Adopt | [`ADDENDUM_002.md`](ADDENDUM_002.md) adopted as written (OD-21). SFAI-001…012 are approved requirements. Adoption is not implementation authorization |

## 2. OD-01 to OD-21 — decided

| ID | Decision | Record |
| --- | --- | --- |
| OD-01 | AMEND | Approve Phase 0 as a planning foundation conditional on the adopted review. Do not declare M0 complete. |
| OD-02 | AMEND | CI first for verification, but immediate containment of exposed production risks must not wait. Sequence expanded in tracker. |
| OD-03 | APPROVE | Immediate session recovery, then secure sessions and revocation before broader beta. |
| OD-04 | AMEND | `localStorage` only as a temporary controlled-remediation exception. Secure session storage before broader beta. Prohibit shared production browser bearer tokens. |
| OD-05 | AMEND | Keep compatibility temporarily; shorten access-token lifetime after refresh/revocation exist. Verify deployed Compose actually propagates TTL (`AUTH_JWT_TTL_HOURS` is not currently passed in `docker-compose.yml`). |
| OD-06 | APPROVE | Disable unauthenticated passwordless account claiming in production. Preserve existing account data. Require authorized recovery. |
| OD-07 | AMEND | Prefer institution-authorized OAuth or permitted PAT. Canvas cookie-capture authorization is **UNKNOWN**; Nick is asking TAMU. Keep the current cookie path as-is and do not expand it. Unresolved authorization remains a Gate 0C blocker. |
| OD-08 | AMEND | Unofficial QR/`mobile_verify` authorization is **UNKNOWN**; Nick is asking TAMU. Keep the current QR path as-is and do not expand it. Do not treat this as institutional authorization. Unresolved authorization remains a Gate 0C blocker. The earlier “disable unless authorized” end state applies if TAMU does not authorize the method. |
| OD-09 | AMEND | Local storage for private beta only after a database-and-file recovery drill. Do not enable incomplete S3. |
| OD-10 | AMEND | Selected production origin is `mystudyflow.app`. Nick will ask TAMU to unblock it on campus OpenDNS. Until it is unblocked and validated for certificates, API routing, OAuth callbacks, and TestFlight, keep the current sslip.io origin (`https://54.174.177.206.sslip.io`) and keep the `mystudyflow.app` guard in `.github/workflows/ios-testflight.yml`. |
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
| OD-21 | APPROVE | Adopt [`ADDENDUM_002.md`](ADDENDUM_002.md) as written. SFAI-001…012 are approved requirements. Adoption does not authorize AI implementation. |

## 3. Contradictions

Unchanged in substance from the original pack; handling is now bound by the decisions above. Canvas cookie/QR, localStorage sessions, course-centered IA, and current StudyFlow sequences remain contradictions until the corresponding packages land or the capability is disabled. Cookie/QR stay in place for now and are not expanded.

## 4. Still needing owner confirmation

The 2026-12-31 commercial, origin, Canvas, CI-01, and Addendum 002 items are decided. These remain open:

1. Exact numeric limits for the approved free-tier AI caps.
2. TAMU OpenDNS unblock of `mystudyflow.app`, then validation of certificates, API routing, OAuth callbacks, and TestFlight before leaving sslip.io or removing the TestFlight origin guard.
3. TAMU / institutional answer on whether current Canvas cookie capture and QR/`mobile_verify` are authorized. Until then both stay as-is, unexpanded, and Gate 0C remains blocked on this point.
4. Stage 2 implementation evidence for `WP-P0-CI-01` in a separate PR. Gate 0A stays open until that evidence exists.
5. Phase 0 / M0 completion, Gate 0B, and Gate 0C. Production and external beta remain NO_GO.

## 5. Authorized next step

Implement `WP-P0-CI-01` Stage 2 in a separate PR against the cleared R2 plan. Do not implement CI-01 in this documentation PR. Do not implement AI work from Addendum 002 until a later package is separately authorized. Default remains: no expansion of Canvas cookie or QR methods while authorization is unknown.
