# WP-P0-CI-01 Stage 3 evidence

**Work package:** WP-P0-CI-01 — CI restoration and bearer test harness  
**PR:** https://github.com/nickrwynn/planner/pull/3  
**Base:** `main` at `d16d22550911ea2f58f08a647f1124c7ab3f58ac`  
**Verified implementation SHA:** `1ef7bb4c874c4d77ea06dc19124b2407b03ae95a`  
**Plan:** [`WP-P0-CI-01_STAGE1_PLAN.md`](WP-P0-CI-01_STAGE1_PLAN.md) R2, plus the later rewrite-specific routes-manifest clarification on PR #2.

This document records executed CI evidence. Unexecuted tests are not marked passed. Gate 0A is not declared here.

## 1. Final commit identities

| Field | Value |
| --- | --- |
| Verified green implementation SHA | `1ef7bb4c874c4d77ea06dc19124b2407b03ae95a` |
| Prior green SHA with the same tree | `2ea770ec1a50cc1b721fb22aed15095df744f50e` |
| Negative-control SHA | `4eb66b27c1414353ca22ba703d9a6cea7e3f17a2` |
| Negative-control revert SHA | `1ef7bb4c874c4d77ea06dc19124b2407b03ae95a` |

`2ea770e` and `1ef7bb4` have identical trees. The negative-control commit is not present on the candidate.

## 2. Changed-file manifest vs Stage 2 allowlist

| File | Allowlist status |
| --- | --- |
| `.github/workflows/ci.yml` | Allowlisted |
| `apps/web/package.json` | Allowlisted (Playwright pin and e2e script selection) |
| `pnpm-lock.yaml` | Allowlisted (Playwright specifier pin) |
| `apps/web/Dockerfile` | Allowlisted |
| `apps/web/playwright.config.ts` | Allowlisted |
| `apps/web/e2e/auth-bearer.spec.ts` | Allowlisted (new) |
| `apps/web/e2e/full-flow.spec.ts` | Allowlisted for `/backend` mock retarget; also received two selector updates so existing assertions remain reachable |
| `apps/web/e2e/upload-search.spec.ts` | Allowlisted (`/backend` mock retarget only) |
| `apps/web/e2e/a11y.spec.ts` | Allowlisted (`/backend` mock retarget only) |
| `apps/web/e2e/ipad-web-smoke.spec.ts` | Allowlisted (`/backend` mock retarget only) |
| `docker-compose.yml` | Allowlisted (build-time `API_INTERNAL_BASE_URL`) |
| `env.example` | Allowlisted (test auth-mode pairing). `.env.example` is a symlink to this file. |
| `apps/web/next.config.mjs` | Not changed; build-time env was sufficient |
| `apps/api/pytest.ini` / `pyproject.toml` | Not needed; `python -m pytest` restored imports |
| `apps/web/components/AppNav.tsx` | Outside original allowlist. Restored Resources/Search sidebar links so the existing iPad smoke assertions remain true. |
| `apps/api/app/search/keyword.py` | Outside original allowlist. Added OR fallback helper. |
| `apps/api/app/search/hybrid.py` | Outside original allowlist. Keyword-only retrieval falls back to OR when AND returns no chunks, so the existing Ask citation assertion remains true. |
| `docs/spec/wp/WP-P0-CI-01_STAGE3_EVIDENCE.md` | Stage 3 evidence deliverable requested by the owner; not a Stage 2 runtime change. |

No auth/session application changes, production deploys, secrets, or `ios-v*` tags.

## 3. CI runs and job results

### Verified candidate `1ef7bb4`

PR run: https://github.com/nickrwynn/planner/actions/runs/52952740541  
Push run: https://github.com/nickrwynn/planner/actions/runs/52952734346

| Job | Result | Job URL | Counts / notes |
| --- | --- | --- | --- |
| migrations | success | https://github.com/nickrwynn/planner/actions/runs/52952740541/job/163946128496 | upgrade/downgrade/upgrade + integrity check |
| api_tests | success | https://github.com/nickrwynn/planner/actions/runs/52952740541/job/163946128784 | collected 145; 145 passed; reliability subset 82 passed |
| api_tests_postgres | success | https://github.com/nickrwynn/planner/actions/runs/52952740541/job/163946128903 | 6 passed, including expired-token coverage in `test_auth_bearer.py` |
| web_lint | success | https://github.com/nickrwynn/planner/actions/runs/52952740541/job/163946128796 | lint, typecheck, build on Node 20.20.2; frozen lockfile |
| worker_smoke | success | https://github.com/nickrwynn/planner/actions/runs/52952740541/job/163946128900 | worker import ok |
| e2e | success | https://github.com/nickrwynn/planner/actions/runs/52952740541/job/163946128930 | discovered 79; 79 passed; release-critical 15 passed; no skips |
| e2e_bearer | success | https://github.com/nickrwynn/planner/actions/runs/52952740541/job/163946128857 | discovered 6; 6 passed; no skips |

Earlier identical-tree candidate `2ea770e` was also fully green:

- PR: https://github.com/nickrwynn/planner/actions/runs/52951469840
- Push: https://github.com/nickrwynn/planner/actions/runs/52951464008

On that run, bearer logs recorded:

- runner `Ubuntu 24.04.5 LTS`
- Node `v20.20.2`
- Playwright `Version 1.59.1`
- `pnpm install --frozen-lockfile` → `Lockfile is up to date`
- `AUTH_JWT_SECRET_LENGTH=64` (value masked)
- `rewrite_source=/backend/:path*`
- `rewrite_destination=http://api:8000/:path*`
- `/backend/health` → `{"status":"ok","postgres":{"ok":true,"error":null},"redis":{"ok":true,"error":null}}`

### Negative control

Disposable commit `4eb66b2` added `disposable negative control` to the bearer suite.

- PR run failed: https://github.com/nickrwynn/planner/actions/runs/52952166790
- Failed job: https://github.com/nickrwynn/planner/actions/runs/52952166790/job/163944266722
- Discovery listed the extra test and `Total: 7 tests in 1 file`; the required job then failed the expected-count gate (`test "$BEARER_COUNT" -eq 6`).

The commit was reverted. The failing assertion is not on the candidate.

## 4. Toolchain and Node 20 vs 22

| Item | Recorded value |
| --- | --- |
| Runner | `ubuntu-24.04` / Ubuntu 24.04.5 LTS |
| Playwright | 1.59.1; Chromium install succeeded on that runner |
| pnpm | 9.12.3, frozen lockfile in CI and the web image |
| Python | 3.12 |
| Node in CI / web image | 20 (`v20.20.2` on the recorded bearer job) |

Node decision: keep Node 20 for web CI and the web image.

Evidence:

- CI `web_lint` passed on Node 20.20.2: lint, typecheck, and `next build`.
- Local Node 20.19.0: `pnpm lint`, `pnpm --filter @planner/web typecheck`, and `pnpm --filter @planner/web build` succeeded.
- Local Node 22.14.0: the same lint/typecheck/build commands succeeded.
- `@capacitor/cli@8.5.1` declares `engines.node >=22`, but that engine field did not fail Node 20 web lint/build/e2e. iOS remains on Node 22 in its own workflow. No Node pin change was required for this package.

## 5. Non-secret effective bearer config

From the green bearer job:

- `AUTH_MODE=bearer`
- `API_AUTH_MODE=bearer`
- `NEXT_PUBLIC_API_AUTH_MODE=bearer`
- `NEXT_PUBLIC_API_BASE_URL=/backend`
- `API_INTERNAL_BASE_URL=http://api:8000`
- `APP_RUNTIME_PROFILE=prod`
- `APP_ENV=production`
- `CORS_ORIGINS=http://localhost:3000`
- `RATE_LIMIT_ENABLED=true`
- empty `NEXT_PUBLIC_API_BEARER_TOKEN`, `API_BEARER_TOKEN`, and dev user-id fallbacks
- empty Canvas, Google, Cursor, and OpenAI credentials
- ephemeral synthetic JWT secret, length 64, value masked

Dev e2e used matched `AUTH_MODE=dev`, `API_AUTH_MODE=dev`, `NEXT_PUBLIC_API_AUTH_MODE=dev`.

## 6. Acceptance-gate checklist

| Gate | Result |
| --- | --- |
| 1. Both pytest invocations use a correct import configuration | Pass. `python -m pytest`; 145 collected and passed. |
| 2. Existing coverage and assertions preserved | Pass. No skips. Existing specs still run. Selector/nav/retrieval follow-ups kept the original assertions reachable. |
| 3. Runner/Playwright pair demonstrated | Pass. Playwright 1.59.1 installed and ran on `ubuntu-24.04`. |
| 4. Installs use the lockfile | Pass. CI and the web image used frozen installs. |
| 5. Dev e2e passes with effective `/backend` mocks | Pass. 79/79. Locally, pointing the courses first-load mock at `http://localhost:8000` or removing it made the test fail; restoring `/backend` made it pass. |
| 6. Bearer e2e uses a production-equivalent stack and real UI auth, including build-time rewrite to `http://api:8000/:path*` | Pass. Parsed routes-manifest destination matched; `/backend/health` succeeded. |
| 7. Registration, login, protected access, unauthorized rejection, and cross-user isolation tested | Pass. 6/6 bearer tests. |
| 8. No live production credentials | Pass. |
| 9. Required jobs fail when tests fail, including disposable negative control | Pass. Negative-control run failed `e2e_bearer`. |
| 10. Every required CI job passes on the candidate SHA | Pass on `1ef7bb4`. |
| 11. Evidence lists job IDs, counts, versions, and non-secret config | Pass. This document. |

## 7. Known limitations

- Alembic revision `0004` still inserts passwordless `dev@example.com` when the users table is empty. The bearer job does not run the seed CLI. Account-claim lockdown remains WP-P0-AUTH-02A.
- Session recovery, refresh, and secure cookies remain WP-P0-AUTH-01.
- Three follow-up files were outside the original Stage 2 allowlist and were required to keep existing assertions passing without skips: `AppNav.tsx`, `keyword.py`, and `hybrid.py`. `full-flow.spec.ts` also received selector updates beyond `/backend` retargeting.
- GitHub Actions warns that some actions still target Node 20 and are being forced to Node 24. Web lint/build/e2e themselves ran on Node 20.
- This package does not declare Gate 0A. Independent review of this evidence is still required.

## 8. Release recommendation

Recommend merging PR #3 after the Stage 3 evidence commit itself is green. Do not treat this as production GO. Gate 0A remains an independent declaration. Later P0 packages still own session recovery, claim lockdown, deploy, storage, and secret stability.
