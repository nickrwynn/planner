# WP-P0-CI-01 Stage 1 plan — R2

**Status:** Stage 1 R2 **CLEARED** 2026-12-31 at `8cb2c0b2745c586544949b1de8657e4cf8870a97`. Stage 2 implementation is authorized in a **separate** PR. This documentation PR does not implement it.  
**Prior plan head:** `a55c2dede503261ac499fa828b215f03f1e5be6e`  
**R2 review:** [`../reviews/2026-12-31_PHASE0_REREVIEW.md`](../reviews/2026-12-31_PHASE0_REREVIEW.md)  
**Pinned runtime baseline:** `9d023630edc930d7c36efb27ffe8c121306d8e6e`  
**This document does not change CI, code, or infrastructure.**

Gate 0A remains OPEN until Stage 2 evidence exists. Later plan text at `d55943c` only tightened the routes-manifest check to a parsed `/backend` rewrite assertion; Stage 2 follows the current plan.

## 1. Pinned identities

| Field | Value |
| --- | --- |
| Repository | `nickrwynn/planner` |
| Runtime baseline | `9d023630edc930d7c36efb27ffe8c121306d8e6e` |
| Prior reviewed documentation head | `ffd9b911b8d1dab12c6ca5ed04064b9df715cf60` |
| Documentation head reviewed for R2 | `a55c2dede503261ac499fa828b215f03f1e5be6e` |
| Adopted R2 plan SHA | recorded after this plan is committed; do not reuse the prior head as the R2 identity |
| Failing baseline CI | run `52936071903`; PR run `52945075054` fails the same `api_tests` and `e2e` jobs |

## 2. Exact implementation scope and file allowlist

### In scope

- Repair Python imports for both `api_tests` pytest invocations via `python -m pytest`.
- Pin a demonstrated runner/Playwright pair.
- Frozen JS installs in CI and the web image.
- Disjoint Playwright selection for dev e2e and bearer e2e.
- Repair browser route intercepts so mocked error/retry tests hit the browser’s actual `/backend` requests.
- Production-equivalent bearer stack with real UI login and two-user ownership checks.
- Preserve existing tests, assertions, release-critical subset, migrations, Postgres, worker, lint, typecheck, and build.
- Keep failures blocking.

### File allowlist

Stage 2 may change only:

- `.github/workflows/ci.yml`
- `apps/api/pytest.ini` or `apps/api/pyproject.toml` (pytest config only)
- `apps/web/package.json` (Playwright pin and e2e script selection only)
- `pnpm-lock.yaml` (only if a pin changes)
- `apps/web/Dockerfile` (copy lockfile; frozen install; build args including `API_INTERNAL_BASE_URL`)
- `apps/web/playwright.config.ts` (projects / test selection only)
- `apps/web/e2e/auth-bearer.spec.ts` (new)
- `apps/web/e2e/full-flow.spec.ts`, `upload-search.spec.ts`, `a11y.spec.ts`, `ipad-web-smoke.spec.ts` — **only** to retarget `page.route` handlers from `http://localhost:8000` to the browser path `/backend/...`, preserving every assertion
- `apps/web/next.config.mjs` — only if Stage 2 proves the built image cannot proxy `/backend` without a narrow rewrite-target fix
- `docker-compose.yml` — only to pass the explicit test env listed in §5.3
- `env.example` / `.env.example` — only to document the test auth-mode pairing

No auth/session application changes. No other specs, routes, models, migrations, native projects, or deploy scripts.

## 3. Requirement-to-control-to-test matrix

| Requirement | Control | Test |
| --- | --- | --- |
| SF-TST-001 | Gate 0A jobs execute and fail closed | T-CI-001 |
| SF-GOV-001 | Allowlist; no skip/continue-on-error | T-CI-002 |
| SF-SEC-001 | Real browser bearer auth and ownership | T-AUTH-E2E-* |
| SF-SEC-001 | Dev e2e remains effective | T-E2E-DEV-* |
| SF-OPS-001 | Frozen installs and pinned toolchain | T-CI-003 |

## 4. Baseline failures and harness defects

1. `api_tests` runs `pytest -q`; conftest cannot import `app`. `python -m pytest` from `apps/api` collected 145 tests locally.
2. `e2e` fails installing Playwright 1.59.1 Chromium on `ubuntu26.04-x64`.
3. CI sets API `AUTH_MODE=dev` only. Web defaults remain bearer.
4. `playwright.config.ts` sets `testDir: "./e2e"` with no project split. The workflow runs the whole suite, then the release-critical subset.
5. Browser calls use `NEXT_PUBLIC_API_BASE_URL=/backend` (`env.example`, `apps/web/lib/api.ts`). These specs mock `http://localhost:8000`:
   - `full-flow.spec.ts`
   - `upload-search.spec.ts`
   - `a11y.spec.ts`
   - `ipad-web-smoke.spec.ts` (same defect; include in the harness repair)
   Request-fixture calls to `:8000` may stay. Browser `page.route` handlers must match `/backend/...` or `**/backend/...`.
6. `apps/web/Dockerfile` uses Node 20, does not copy `pnpm-lock.yaml`, and installs with `--frozen-lockfile=false`. It bakes `NEXT_PUBLIC_*` but not `API_INTERNAL_BASE_URL`. `next.config.mjs` rewrite target is `API_INTERNAL_BASE_URL` or `API_PROXY_TARGET` or `http://localhost:8000`. Next.js evaluates `rewrites()` during `next build` and stores the destination in `.next/routes-manifest.json`. `APP_RUNTIME_PROFILE=prod` runs `next start`, so a runtime Compose `API_INTERNAL_BASE_URL` does not change the baked rewrite. Without a build-time value, the production image proxies `/backend` to `http://localhost:8000` inside the web container. Compose currently bind-mounts the image `.next` directory, so the baked manifest is what `next start` serves.
7. Lockfile `@capacitor/cli@8.5.1` declares `engines.node >=22`. CI and the web image use Node 20. iOS workflow uses Node 22. Current `web_lint` passes on Node 20, so the engine field is not currently failing CI. Stage 2 must record whether Node 20 remains sufficient for web lint/build/e2e, or pin Node 22 consistently. Do not change Node without that evidence.

## 5. Proposed remediation

### 5.1 Pytest

Both `api_tests` commands become `python -m pytest -q` from `apps/api`. Confirm 145 tests still collect and the reliability subset still runs.

### 5.2 Disjoint Playwright selection

- Dev job runs only the existing specs, including the current release-critical subset as a second command or project.
- Bearer job runs only `e2e/auth-bearer.spec.ts`.
- Each job asserts a nonzero discovered/run count equal to the expected suite size.
- Do not use `test.skip`, `continue-on-error`, or dropping specs.

### 5.3 Production-equivalent bearer stack

Explicitly set:

- `AUTH_MODE=bearer`
- `API_AUTH_MODE=bearer`
- `NEXT_PUBLIC_API_AUTH_MODE=bearer`
- `APP_ENV=production` and `APP_RUNTIME_PROFILE=prod`
- non-default ephemeral synthetic `AUTH_JWT_SECRET` of at least 32 characters
- explicit local `CORS_ORIGINS`
- `RATE_LIMIT_ENABLED=true`
- fresh isolated DB and storage volumes
- no `NEXT_PUBLIC_API_BEARER_TOKEN`, `API_BEARER_TOKEN`, or dev user-id fallbacks
- no live Canvas, Google, or Cursor credentials

Build the web image with the bearer/`/backend` public args **and** build-time `API_INTERNAL_BASE_URL=http://api:8000`. Pass that value as a Docker build arg and Compose build arg. Do not rely on runtime Compose environment to retarget the production rewrite. After build, parse `.next/routes-manifest.json` as JSON and inspect the `rewrites` object (`beforeFiles`, `afterFiles`, and `fallback`). Require the rule whose `source` is `/backend/:path*` to have `destination` `http://api:8000/:path*`, and require that no rewrite destination for that source is `http://localhost:8000/:path*`. Do not use a file-wide substring search: the same manifest stores the CSP header, and `next.config.mjs` already lists both `http://localhost:8000` and `http://api:8000` in `connect-src`. Then wait for `/backend/health` through the web origin and for web readiness. Clean up on failure. Do not seed `dev@example.com` or any passwordless claimable account.

`next.config.mjs` itself need not change if the build-time env is present. Middleware rewrites are out of scope. Runtime-only Compose env wiring is not an accepted fix for the prod bearer image.

### 5.4 Real browser auth and ownership

Bearer spec must:

1. Register user A through the UI.
2. Create a course as A through the real same-origin network.
3. Call `/auth/me` with the session and confirm A’s identity.
4. Sign out or open a fresh context; confirm the login wall with no session.
5. Log in through the UI.
6. Register user B with a differently named course.
7. Assert A cannot read B’s course and B cannot read A’s course.
8. Assert missing token, invalid token, and wrong password are rejected.
9. Keep existing API expired-token rejection coverage in `test_auth_bearer.py`.

Do not mock login or inject JWTs for the bearer success path. Do not log tokens or passwords. Traces must not retain credentials.

### 5.5 Dev harness intercepts

Retarget browser mocks to `/backend`. After repair, the existing error/retry tests must fail if the mock is removed or pointed at the wrong path, proving the mock is actually hit. Preserve assertions.

### 5.6 Reproducibility and negative control

- Candidate pair: Playwright `1.59.1` on `ubuntu-24.04`, accepted only after a demonstrated install.
- Frozen installs in CI and the web image.
- Record Node version decision from §4.7.
- In an isolated disposable run, add a temporary failing assertion, prove the required job fails, then remove it. Do not leave the failing assertion on the candidate.
- Stage 2 evidence: candidate SHA, job IDs/links, discovery/run counts, runner and Playwright versions, lockfile install log, non-secret effective config. Do not mark unexecuted tests passed.

## 6. Test matrix

| ID | Type | Case | Expected |
| --- | --- | --- | --- |
| T-CI-010 | positive | `python -m pytest -q` | 145 tests collect and run |
| T-CI-011 | regression | reliability subset | same files |
| T-CI-012 | regression | migrations, postgres, worker, web_lint | pass |
| T-CI-013 | positive | Playwright install on pinned runner | succeeds |
| T-CI-016 | positive | prod web image `/backend` rewrite | parsed `rewrites` entry for `/backend/:path*` has destination `http://api:8000/:path*`; `/backend/health` succeeds |
| T-CI-015 | positive | suite discovery counts | nonzero and equal to expected |
| T-E2E-DEV-001 | regression | existing specs in matched dev mode | execute; assertions preserved |
| T-E2E-DEV-002 | positive | error/retry mocks on `/backend` | mocked response observed |
| T-AUTH-E2E-001 | positive | UI register | session established |
| T-AUTH-E2E-002 | positive | UI login after fresh context | `/auth/me` returns that user |
| T-AUTH-E2E-003 | negative | missing/invalid token | 401 |
| T-AUTH-E2E-004 | negative | wrong password | rejected |
| T-AUTH-E2E-005 | negative | no session | login wall |
| T-AUTH-E2E-006 | negative | cross-user course access | denied; distinct course data |
| T-AUTH-E2E-007 | regression | API expired token | 401 |
| T-CI-014 | negative | disposable failing assertion | required job fails |

## 7. Toolchain record

| Item | R2 proposal |
| --- | --- |
| Python | 3.12 |
| Node | 20 for current web CI, unless Stage 2 evidence requires 22 |
| pnpm | 9.12.3, frozen lockfile |
| Playwright | 1.59.1 if ubuntu-24.04 install succeeds |
| Runner | `ubuntu-24.04` candidate |
| Secrets | synthetic only |

## 8. Exclusions

- Session recovery, refresh, secure cookies
- Account-claim lockdown, token-purpose fixes
- Deploy, S3, Canvas policy, AI implementation
- Learning Paths, StudyFlows, calendar features
- Weakened or skipped tests
- Live credentials
- Production deploys

## 9. Rollback

Revert the Stage 2 commits. CI returns to the current red baseline. No data migration.

## 10. Stage 2 acceptance gates

Stage 2 is cleared to start in a separate implementation PR. This documentation PR does not implement it.

1. Both pytest invocations run with a correct import configuration.
2. Existing coverage and assertions are preserved.
3. Runner/Playwright pair is demonstrated.
4. Installs use the lockfile.
5. Dev e2e passes with effective `/backend` mocks.
6. Bearer e2e uses a production-equivalent stack and real UI auth, including a build-time `/backend` rewrite whose parsed routes-manifest destination is `http://api:8000/:path*`.
7. Registration, login, protected access, unauthorized rejection, and cross-user isolation are tested.
8. No live production credentials.
9. Required jobs fail when tests fail, including the disposable negative control.
10. Every required CI job passes on the candidate SHA.
11. Evidence lists job IDs, counts, versions, and non-secret config.

Gate 0A is not declared by this plan.
