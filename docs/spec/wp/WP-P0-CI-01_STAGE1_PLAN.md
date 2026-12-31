# WP-P0-CI-01 Stage 1 plan — CI restoration and bearer test harness

**Status:** Stage 1 planning only. Implementation is **not** authorized.  
**Authorization:** Addendum 001 / review §14.7  
**Pinned base:** `9d023630edc930d7c36efb27ffe8c121306d8e6e`  
**Planning branch head at review:** `ffd9b911b8d1dab12c6ca5ed04064b9df715cf60`  
**This document does not change CI, code, or infrastructure.**

## 1. Pinned base identity

| Field | Value |
| --- | --- |
| Repository | `nickrwynn/planner` |
| Base branch | `main` |
| Base SHA | `9d023630edc930d7c36efb27ffe8c121306d8e6e` |
| iOS build | 22 |
| Failing baseline CI run | `https://github.com/nickrwynn/planner/actions/runs/52936071903` |
| `api_tests` job | `163890439604` |
| `e2e` job | `163890439654` |

## 2. Exact implementation scope and file allowlist

### In scope

- Repair Python package import handling for both CI `api_tests` pytest invocations.
- Establish a supported Playwright/runner combination.
- Enforce reproducible JS dependency installation in CI and, if required for the e2e image, the web Dockerfile lockfile copy/frozen install.
- Preserve existing development-mode e2e coverage.
- Correct frontend/API authentication-mode mismatches in test environments.
- Add an isolated production-equivalent bearer e2e path.
- Verify registration, login, protected access, and unauthorized-request rejection.
- Preserve migrations, Postgres tests, worker smoke, lint, typecheck, and build.
- Keep failing jobs blocking.

### File allowlist

Only these paths may change in Stage 2, and only as needed for the scope above:

- `.github/workflows/ci.yml`
- `apps/api/pytest.ini` or `apps/api/pyproject.toml` (new pytest config only)
- `apps/web/package.json` (Playwright pin only)
- `pnpm-lock.yaml` (only if the Playwright pin changes)
- `apps/web/Dockerfile` (copy lockfile; frozen install)
- `apps/web/playwright.config.ts`
- `apps/web/e2e/auth-bearer.spec.ts` (new)
- `env.example` / `.env.example` only if required to document test auth-mode pairing
- `docker-compose.yml` only if required to pass matching test auth-mode variables

No other application routes, models, migrations, native projects, or deploy scripts.

## 3. Requirement-to-control-to-test matrix

| Requirement | Control | Test |
| --- | --- | --- |
| SF-TST-001 | Gate 0A CI jobs execute and fail closed | T-CI-001 workflow run on candidate SHA |
| SF-GOV-001 | Narrow allowlist; no weakened tests | T-CI-002 diff review vs allowlist |
| SF-SEC-001 | Bearer e2e covers register/login/protect/reject | T-AUTH-E2E-001 |
| SF-SEC-001 | Dev-mode e2e still runs | T-E2E-DEV-001 |
| SF-OPS-001 | Frozen JS installs | T-CI-003 lockfile install |

## 4. Reproduction of baseline CI failures

Independently reproduced:

1. **`api_tests`:** CI runs `pytest -q` with `working-directory: apps/api` and no `PYTHONPATH`. Log: `ModuleNotFoundError: No module named 'app'` in `tests/conftest.py`. Locally, `python -m pytest` from `apps/api` collected 145 tests; the `pytest` console script failed with the same error. `api_tests_postgres` passes because the API image sets `PYTHONPATH=/app`.
2. **`e2e`:** After stack start, `playwright install --with-deps chromium` failed: `Playwright does not support chromium on ubuntu26.04-x64` with Playwright 1.59.1 resolved from `@playwright/test@^1.54.2`.
3. **Auth-mode mismatch:** `env.example` sets `AUTH_MODE=bearer` and `NEXT_PUBLIC_API_AUTH_MODE=bearer`. CI e2e starts Compose with `AUTH_MODE=dev` only. The web container still defaults `NEXT_PUBLIC_API_AUTH_MODE` to bearer. Browser specs such as `a11y.spec.ts` `page.goto("/")` can therefore hit the login wall even after Playwright installs. API request specs call `:8000` directly and rely on dev mode.

## 5. Proposed remediation

1. Change both `api_tests` pytest commands to `python -m pytest -q` from `apps/api`, or set `PYTHONPATH=apps/api`. Prefer `python -m pytest` as the review recommended, then verify the same 145 tests still collect and run.
2. Pin the e2e runner to a Playwright-supported Ubuntu image **or** pin Playwright to a version that supports the runner actually used. Do not leave `ubuntu-latest` + unpinned Playwright.
3. Use `pnpm install --frozen-lockfile` in CI. Copy `pnpm-lock.yaml` into the web image and install frozen.
4. For the existing dev e2e job, set **both** API `AUTH_MODE=dev` and web `API_AUTH_MODE` / `NEXT_PUBLIC_API_AUTH_MODE=dev` so frontend and API match.
5. Add a second e2e job or Compose profile with bearer mode, production-equivalent auth settings, synthetic users, and no production secrets.
6. Do not delete or skip existing tests. Do not mark jobs non-blocking.

Session-recovery UI (`/auth/me` boot check) is **out of scope**; that is AUTH-01.

## 6. Positive, negative, and regression test matrix

| ID | Type | Case | Expected |
| --- | --- | --- | --- |
| T-CI-010 | positive | `python -m pytest -q` in `api_tests` | suite executes; existing tests remain |
| T-CI-011 | regression | reliability subset still runs | same files as today |
| T-CI-012 | regression | migrations / postgres / worker / web_lint | still pass |
| T-CI-013 | positive | Playwright installs Chromium | install step succeeds |
| T-E2E-DEV-001 | regression | existing Playwright specs in matched dev auth | execute; failures remain blocking |
| T-AUTH-E2E-001 | positive | register + login | token issued; `/auth/me` 200 |
| T-AUTH-E2E-002 | positive | bearer access to `/courses` | 200 for owner |
| T-AUTH-E2E-003 | negative | missing token | 401 |
| T-AUTH-E2E-004 | negative | invalid token | 401 |
| T-AUTH-E2E-005 | negative | wrong password | 401 |
| T-AUTH-E2E-006 | negative | browser without session in bearer mode | login wall, not dashboard data |
| T-CI-014 | negative | introduce a failing assertion | workflow fails |

Expired-token UI recovery is AUTH-01, not CI-01. CI-01 may assert API 401 on an expired token if cheap, but must not implement client recovery.

## 7. Dependency and runner configuration

| Item | Proposal |
| --- | --- |
| Python | 3.12, existing `apps/api/requirements.txt` |
| Node | 20 |
| pnpm | 9.12.3, frozen lockfile |
| Playwright | pin exact version compatible with the chosen runner; record resolved version in Stage 2 evidence |
| Runner | pin `ubuntu-24.04` or another image Playwright officially supports; do not use unpinned `ubuntu-latest` if it resolves to 26.04 |
| Secrets | CI uses synthetic users and `env.example`-class non-production secrets only |
| Compose | two profiles or two jobs: `dev` e2e and `bearer` e2e |

## 8. Explicit exclusions

- Session-recovery redesign, refresh tokens, secure cookie migration
- Account-claim lockdown, JWT purpose separation
- Deploy, Lightsail, S3, Canvas policy
- Learning Paths, StudyFlows, calendar features
- Weakening, skipping, or un-requiring failing tests
- Live production credentials, live Canvas, live Cursor
- Production deploys

## 9. Rollback strategy

Revert the Stage 2 commit(s). CI returns to the current red baseline. No data migration is involved. If a lockfile pin must be undone, restore the previous `pnpm-lock.yaml` and `package.json`.

## 10. Stage 2 acceptance gates

Stage 2 may start only after this plan is independently reviewed and authorized.

Stage 2 is acceptable only if all are true on the candidate SHA:

1. Both ordinary pytest invocations execute successfully with a correct package import configuration.
2. Existing test coverage is preserved.
3. Playwright and the runner use a demonstrated compatible combination.
4. Dependency installation uses the repository lockfile.
5. Existing development-mode e2e tests execute and pass.
6. A separate bearer-authentication e2e path runs against an isolated production-equivalent configuration.
7. Valid registration, login, protected-resource access, and unauthorized-request rejection are tested.
8. The test environment does not use live production credentials.
9. The workflow fails when required tests fail.
10. Every required CI job passes on the candidate SHA.

Do not remove failing tests, disable security checks, or mark required jobs non-blocking to obtain green CI.

Return Stage 2 evidence for independent review. Gate 0A is not declared by this plan.
