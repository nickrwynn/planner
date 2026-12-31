# Owner decisions required

**Master spec:** [`MASTER_SPEC.md`](MASTER_SPEC.md)  
**Audience:** Nick Wynn  
**Rule:** these items must not be silently decided in implementation PRs (spec §84).

Phase 0 planning is complete enough to approve a first sequence. Feature implementation should wait for the decisions marked **blocking**.

## 1. Spec table — decisions and assumptions requiring verification

From the master spec. Recommendations, not yet owner-final.

| Item | Proposed direction | Audit note | Owner decision needed |
| --- | --- | --- | --- |
| Scheduling solver | Google OR-Tools CP-SAT | Not in repo today | Approve CP-SAT as the Phase 3 solver, or name an alternative |
| Mastery model | Transparent rules initially; evaluate Bayesian Knowledge Tracing | Current scores are client % and token overlap | Approve rules-first |
| Spaced repetition | Evaluate FSRS | No retention scheduler exists | Approve FSRS evaluation vs SM-2/other |
| Mathematical validation | SymPy and appropriate deterministic tools | Not integrated | Approve SymPy evaluation in Phase 4 |
| Database | Continue PostgreSQL; evaluate pgvector | JSON embeddings today; feasibility doc exists | Approve Postgres-only until measured need |
| Architecture | Modular monolith | Matches current stack | Approve; do not rebuild |
| Navigation | Today, Calendar, Learning Paths, Study, Library, Insights | Current nav is Dashboard, Courses, Calendar | Approve as hypothesis pending usability testing (spec §48) |
| Pricing | Freemium with proposed Plus and Pro tiers | No billing | Confirm prices stay hypotheses until cost/WTP data |
| Development governance | Three-stage planning, implementation, and verification | Not yet practiced on feature WPs | Approve as the process for substantial WPs |
| Initial market | College STEM students, while retaining universal functionality | Current product is TAMU/Canvas-centric | Approve beachhead vs universal day-one UX |

## 2. Additional decisions

| ID | Topic | Why it matters | Recommendation | Blocking? |
| --- | --- | --- | --- | --- |
| OD-01 | Approve this Phase 0 pack as the planning baseline | Later WPs trace here | Approve with edits | **Yes** |
| OD-02 | First work-package sequence | Spec asks for sequence before implementation | See §5 | **Yes** |
| OD-03 | Production auth recovery vs full session redesign | TestFlight-class `Invalid bearer token` | Do recovery + stable secrets first; refresh/revoke immediately after | **Yes** |
| OD-04 | Access token storage | JWT in `localStorage` | Keep short-term with XSS hardening; plan httpOnly/Keychain | No for first recovery WP |
| OD-05 | Access token TTL | 30 days, no refresh | Keep until refresh exists; then shorten | After OD-03 |
| OD-06 | Account claiming | Register takes passwordless rows | Disable in production now | **Yes** |
| OD-07 | Canvas cookie capture | TAMU Duo workaround | Allow as documented temporary path **or** require OAuth/PAT only | **Yes** before Canvas work |
| OD-08 | Canvas QR / `mobile_verify` | Unofficial client impersonation | Disable unless institution authorizes | **Yes** before expanding Canvas |
| OD-09 | Storage backend | S3 incomplete | Stay on local disk + backups for private beta | **Yes** before any S3 switch |
| OD-10 | Production origin | sslip.io vs CloudFront vs mystudyflow.app | Pick one origin for TestFlight and API | **Yes** for deploy WP |
| OD-11 | Keep Capacitor remote WebView | Spec: no native rewrite without need | Keep | No |
| OD-12 | Learning Path vs Course | Migration shape | Keep `courses` as compatibility facade in Phase 1 | **Yes** before M1 |
| OD-13 | Current StudyFlow default mapping into six stages | Migration UX | Use mapping in design E; owner may reorder | Before M2 |
| OD-14 | Quiz fail default | Current `restart_sequence` vs spec targeted remediation | Change default to targeted remediation | Before M2 gates |
| OD-15 | AI provider | Cursor SDK today | Keep Cursor as adapter; do not block M0 on multi-provider | No |
| OD-16 | Calendar scope for first release | Spec flagship | Manual calendar remains; AI calendar is M3 | No |
| OD-17 | Grades UI copy | Completion vs grade | Keep “complete”; add real grades only with Canvas grade data | No |
| OD-18 | Private beta user data / FERPA | College students | Legal review before institutional claims; no compliance claims now | Before institutional sales |
| OD-19 | CI runner / Playwright pin | e2e broken on ubuntu 26.04 | Pin OS or Playwright | **Yes** for CI WP |
| OD-20 | Whether PR #1 FUNCTIONALITY.md merges separately | Useful index | Optional; Phase 0 docs stand alone | No |

## 3. Contradictions between current functionality and the spec

| Current | Spec | Proposed handling |
| --- | --- | --- |
| Course/Canvas is the root | Universal Learning Paths; LMS optional | Phase 1 paths; keep courses |
| StudyFlows = excerpt retrieval loop | Six-stage lifecycle | Phase 2 engine; migrate actions into stages |
| Templates in localStorage | Server-authoritative templates | Phase 2 persist; migrate keys |
| Quiz fail restarts sequence | Targeted remediation default | OD-14 |
| Token-overlap “comprehension” | Meaningful assessment | Phase 4 rubric |
| Completion % as course progress | Outcomes ≠ completion | Keep completion labeled as completion; add mastery later |
| Manual calendar | NL multi-alternative AI calendar | Phase 3; keep manual editor |
| Dashboard is settings/Canvas heavy | Today-style priorities | Phase 7, can start earlier |
| Nav hides notes/search/lab | Spec IA | OD navigation row |
| Canvas cookie/QR | Authorized OAuth preferred | OD-07, OD-08 |
| Cursor agent as the AI | Provider-independent orchestration | Adapter now, routing later |
| AUTH_MODE=dev e2e | Production-mode auth tests | CI WP |
| Academic Ask prompt copy | Universal learning | Soften copy when paths land |

## 4. Residual risks if owner delays

- TestFlight users can remain stuck with invalid sessions after a secret-rotating deploy.
- CI cannot prove API or e2e health.
- Passwordless account claim remains exploitable.
- Clean-clone Lightsail deploy is incomplete.
- Feature work on a red CI baseline will be hard to verify.

## 5. Recommended first work packages (in order)

1. **WP-P0-CI-01** — Restore CI (`PYTHONPATH`/`python -m pytest`, Playwright/runner, start bearer e2e). Without this, later security and feature claims cannot be verified.
2. **WP-P0-AUTH-01** — Session recovery: `/auth/me` on boot, 401 clears session, no raw `Invalid bearer token` on dashboard/Canvas.
3. **WP-P0-AUTH-02** — Stable JWT/integrations secrets across deploy; disable production account claiming; negative tests.
4. **WP-P0-OPS-01** — Deploy completeness (missing `user-data.sh` or replacement), production Compose does not publish Postgres/Redis, single public origin.
5. **WP-P1-LP-01** — Learning Path domain and course backfill, after M0 decisions OD-12 and a green CI baseline.

WP-P0-STO-01 and WP-P0-SEC-01 should follow immediately if beta storage or Canvas expansion is imminent. Six-stage builder and AI calendar should start only after M0, and may then proceed in parallel (spec dependency note).

## 6. Approval requested

Please approve or amend:

- the Phase 0 documents in `docs/spec/`
- the verification table in §1
- OD-01 through OD-10 and OD-12
- the five-package sequence in §5
