# J. Testing and release strategy

**Master spec:** [`MASTER_SPEC.md`](MASTER_SPEC.md) §§86–90, 68  
**Amendments:** [`ADDENDUM_001.md`](ADDENDUM_001.md), [`ADDENDUM_002.md`](ADDENDUM_002.md)  
**Baseline CI:** red on `api_tests` and `e2e` at `9d02363`  
**CI-01:** Stage 1 R2 cleared; Stage 2 implementation belongs in a separate PR. Gate 0A stays open until that evidence exists.

Do not fabricate test evidence. Record command, environment, test counts, results, and candidate SHA. A requirement is not implemented merely because it is documented. Passing tests, production-equivalent configuration, and verified recovery are required.

## 1. Current automated verification

| Layer | What exists | Gap |
| --- | --- | --- |
| API unit/integration | 23 files under `apps/api/tests`; SQLite default; fakeredis | CI console `pytest` cannot import `app` |
| API Postgres | auth/ownership/migrations in Compose | narrow subset |
| Migrations | upgrade/downgrade/upgrade + `check_migrations.py` | keep |
| Web lint/typecheck/build | CI `web_lint` green on baseline | hook warnings only |
| Playwright | 10 specs | CI install failed on ubuntu 26.04; job forces `AUTH_MODE=dev`; no login coverage |
| Worker | import smoke | no chaos/lease CI beyond unit jobs tests |
| iOS | TestFlight workflow | no compile in PR CI; no plugin tests |
| Contract | `scripts/check_web_api_contracts.py` | only Resource/Task fields |

## 2. Target automated verification

### 2.1 Always on PR

- migrations
- API tests with import path fixed
- Postgres ownership/auth
- web lint/typecheck/build
- worker smoke
- Playwright on a supported runner image
- frozen dependency installation
- **development-mode** e2e preserved
- **separate production-equivalent bearer** e2e: register, login, protected access, unauthorized rejection
- frontend and API authentication modes must match in each test environment
- disjoint Playwright selection for dev and bearer suites, with nonzero expected counts
- browser mocks target `/backend`, the path the UI actually calls
- bearer tests use real UI login and two-user ownership checks

### 2.2 Per work package

Follow spec §§87–89 as the package touches scheduling, learning, or security.

Negative tests are mandatory for authz and validation.

### 2.3 Not in CI yet (manual or later)

Live Canvas, Google OAuth, Cursor, Apple Vision, TestFlight. Use recorded fixtures where possible. Do not call live LMS from PR CI without secrets policy.

## 3. Manual testing

- iPad TestFlight: Pencil vs finger, Canvas login plugin, handwriting, PDF, session persistence after deploy
- Dashboard empty/error states
- Calendar manual edit after AI proposals exist
- Accessibility: keyboard builder alternatives, VoiceOver smoke, high contrast
- Restore drill from backup

iPad beta checklists in `docs/product/` may be reused after updating stale claims.

## 4. Beta acceptance

External beta only after Gate 0C. Isolated feature work with synthetic data may start after Gate 0B. Private-owner testing still requires:

- User can sign in, recover from invalid session, and use existing study/calendar features
- No raw `Invalid bearer token` on dashboard
- Database **and** file restore has been drilled, not merely backup creation
- Current Canvas cookie/QR methods may stay as-is for private-owner testing while TAMU authorization is unknown; they must not be expanded
- TestFlight may remain on sslip.io with the origin guard until `mystudyflow.app` is unblocked and validated

Gate 0C still requires a TAMU/institutional answer on Canvas cookie/QR authorization, and a validated production origin before leaving sslip.io. Current private-owner testing may continue with those Canvas methods as-is.

Later betas follow spec §73 as hypotheses (10/30/100 users), not commitments.

## 5. Migrations

- Additive Alembic only in early phases
- CI already upgrades twice and downgrades to `0008`
- Learning Path backfill must be idempotent
- Template migration must preserve in-progress runs
- Secret re-encryption for AEAD needs dual-read

## 6. Release and rollback

Current: Compose + optional Lightsail script; TestFlight tag `ios-v*`.

Required before calling a release:

1. Candidate SHA
2. Green required CI jobs
3. Migration upgrade on a copy of production-like data
4. Health check
5. Rollback command: previous images + alembic downgrade **only if** the WP documented a safe downgrade; otherwise roll forward
6. Health/readiness, authentication, and resource access verified
7. Deployed version matches the approved candidate
8. Failed health checks fail the deploy; `DEPLOY_OK` is not printed on ignored errors
9. iOS: previous TestFlight build remains installable; server APIs stay compatible with build 22 until a forced client update

Single-node rollback is “redeploy previous git SHA with the **same** `.env` secrets”. Secret regeneration is not a rollback strategy. Incomplete or unverified capabilities stay disabled by default.

## 7. Performance baselines (spec §90)

Measure before setting SLOs: dashboard, calendar render, future drag-and-drop, schedule generation, indexing, AI latency, notebook/handwriting, worker throughput.

## 8. Evidence template (spec §86 stage 3)

- Final commit SHA
- Changed files
- Tests run and results
- Migration commands
- Acceptance checklist
- Known limitations
- Unresolved risks
- Release recommendation
