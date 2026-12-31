# WP-P0-CONTAIN-01 Stage 1 plan

**Status:** Stage 1 plan written 2026-12-31. Owner direction in this run authorizes Stage 2 implementation in this same PR after this plan is committed. Production remains **NO_GO**.  
**Pinned runtime baseline:** `9d023630edc930d7c36efb27ffe8c121306d8e6e`  
**Spec pack on main:** `d16d22550911ea2f58f08a647f1124c7ab3f58ac` (PR #2 merged)  
**This Stage 1 document does not itself change CI, application code, or infrastructure.** Stage 2 follows the allowlist below.  
**Live origin (unchanged):** `https://54.174.177.206.sslip.io`  
**Future origin (not switched):** `mystudyflow.app` remains TAMU-blocked. Keep sslip.io and the TestFlight `CAP_SERVER_URL` / `mystudyflow.app` guard.

Gate 0B is not declared by this package. Live internet exposure of Postgres/Redis is **not** probed: this run must not contact the live server.

## 1. Pinned identities

| Field | Value |
| --- | --- |
| Repository | `nickrwynn/planner` |
| Runtime baseline | `9d023630edc930d7c36efb27ffe8c121306d8e6e` |
| Spec / planning pack | `docs/spec/` at `d16d225` after PR #2 merge |
| Governing tracker | [`../H_IMPLEMENTATION_TRACKER.md`](../H_IMPLEMENTATION_TRACKER.md) `WP-P0-CONTAIN-01` |
| Requirements | SF-PRD-005, SF-SEC-003, SF-OPS-001; MASTER_SPEC §93.11–12 |
| Parallel CI package | PR #3 `cursor/wp-p0-ci-01-9f7f` |
| Owner runbook | [`WP-P0-CONTAIN-01_OWNER_RUNBOOK.md`](WP-P0-CONTAIN-01_OWNER_RUNBOOK.md) |

## 2. Exact implementation scope and file allowlist

### In scope

- Written exposure assessment of the listed production risks against `main`, with `file:line` evidence and no secret values.
- Repo-side containment that does not require a live deploy:
  - Stop publishing Postgres and Redis on all host interfaces; bind published ports to loopback only so local/CI host access still works.
  - Pass `AUTH_JWT_TTL_HOURS` through Compose so a deploy override can reach the API. Do **not** shorten the 720-hour default (AUTH-03).
  - Refuse `STORAGE_BACKEND=s3` in the production profile and keep local disk as the durable store (OD-09). Do **not** add `boto3` or complete S3.
- Tests that prove the Compose contract and the production S3 refusal. Do not weaken or skip existing tests.
- Owner runbook for live checks and any production containment the agent must not execute.

### File allowlist

Stage 2 may change only:

- `docs/spec/wp/WP-P0-CONTAIN-01_STAGE1_PLAN.md` (this plan)
- `docs/spec/wp/WP-P0-CONTAIN-01_STAGE3_EVIDENCE.md` (Stage 3)
- `docs/spec/wp/WP-P0-CONTAIN-01_OWNER_RUNBOOK.md` (owner-only production steps)
- `docker-compose.yml` — loopback bind for Postgres/Redis published ports; pass `AUTH_JWT_TTL_HOURS` to the API; mount `docker-compose.yml` read-only at `/docker-compose.yml` so `make test-api` can read the Compose contract without creating a host mountpoint under `apps/api`
- `env.example` — document loopback publish, TTL pass-through, and that S3 stays disabled (`.env.example` is a symlink)
- `apps/api/app/main.py` — production profile rejects `STORAGE_BACKEND=s3`
- `apps/api/app/services/storage/__init__.py` — production profile refuses the S3 backend at storage construction
- `apps/api/tests/test_startup_config.py` — production S3 refusal; keep existing assertions
- `apps/api/tests/test_contain_compose.py` — new Compose contract tests
- `.github/workflows/ci.yml` — **only after CI-01 is on main**, and **only** to update an exact API test-count pin if CI-01 added one

No other specs, routes, models, migrations, native projects, Lightsail scripts, `pg_hba.conf`, auth modules, or TestFlight workflow.

## 3. Requirement-to-control-to-test matrix

| Requirement | Control | Test |
| --- | --- | --- |
| SF-PRD-005 / §93.11 | Production refuses incomplete S3; assessment records remaining exposures | T-CONTAIN-S3-*; Stage 3 assessment |
| SF-SEC-003 | Postgres/Redis published ports bind to `127.0.0.1` | T-CONTAIN-NET-001, T-CONTAIN-NET-002 |
| SF-OPS-001 | Compose passes `AUTH_JWT_TTL_HOURS`; secrets are not rotated | T-CONTAIN-TTL-001 |
| SF-GOV-001 / §93.12 | Allowlist; no live-server commands; no skipped tests | Stage 3 file list and CI |
| OD-09 | Local storage remains the production backend | T-CONTAIN-S3-001 |
| OD-10 | sslip.io and TestFlight origin guard unchanged | T-CONTAIN-ORIG-001 (inspection) |

## 4. Confirmed risks, evidence, and proposed fix

Verification is against `main` at `d16d225` / runtime files unchanged from `9d02363`. No live host, firewall, or database was contacted.

### 4.1 Postgres and Redis published; `pg_hba` uses trust — **confirmed in repo; live exposure unverified**

Evidence:

- `docker-compose.yml:9-10` publishes `"${POSTGRES_PORT}:5432"` on all interfaces.
- `docker-compose.yml:17-18` publishes `"${REDIS_PORT}:6379"` on all interfaces. Redis has no `requirepass`.
- `infra/postgres/pg_hba.conf:9-10` is `trust` for `0.0.0.0/0` and `::/0`.
- Lightsail script opens only 22/80/443 (`scripts/aws-lightsail-up.ps1:70-73`). That firewall is not a substitute for private service networking. Whether 5432/6379 are reachable from the internet is **unverified**.

Stage 2 fix: bind published ports to `127.0.0.1` so a future Compose recreate does not publish DB/Redis on the public VM interfaces. Host-local tools and README `localhost:5432` keep working.

Deferred: authenticated DB, replacing `trust`, Redis AUTH, least-privilege roles, and live firewall confirmation → **OPS-01** plus the owner runbook. Enabling password auth before OPS-02 is unsafe because the Lightsail script regenerates `POSTGRES_PASSWORD` on every run.

### 4.2 Lightsail deploy regenerates `AUTH_JWT_SECRET` — **confirmed in repo; production rotation not executed**

Evidence:

- `scripts/aws-lightsail-up.ps1:41-42` calls `New-AppSecret` for Postgres and JWT on every run.
- `scripts/aws-lightsail-up.ps1:151-168` rewrites `.env`, including `POSTGRES_PASSWORD` and `AUTH_JWT_SECRET`.
- Regenerating the JWT secret invalidates existing sessions. Regenerating the Postgres password can desync `DATABASE_URL` from an already-initialized volume.

Stage 2 fix: **none in the deploy script** (OPS-02 / OPS-01; parallel OPS agents). Owner runbook: do not rerun `aws-lightsail-up.ps1` until secret reuse exists. This agent does not rotate production secrets.

### 4.3 Compose does not pass `AUTH_JWT_TTL_HOURS`; default TTL is 720h — **confirmed**

Evidence:

- `apps/api/app/core/config.py:30` default `auth_jwt_ttl_hours: int = 720`.
- `apps/api/app/services/auth_passwords.py:39` uses that setting, falling back to 720.
- `docker-compose.yml:42-46` passes JWT secret/algorithm/issuer/audience and omits `AUTH_JWT_TTL_HOURS`.
- `env.example:28-29` documents the 720-hour default as a comment only.
- Lightsail `.env` snippet (`scripts/aws-lightsail-up.ps1:151-185`) also omits TTL.

Stage 2 fix: pass `AUTH_JWT_TTL_HOURS: ${AUTH_JWT_TTL_HOURS:-720}` into the API service. Do not shorten TTL here (OD-05 / AUTH-03).

### 4.4 Account claiming on register — **confirmed; not implemented here**

Evidence:

- `apps/api/app/api/routes/auth.py:58-69` assigns a password to any existing user whose `password_hash` is null, including outside dev mode.
- `apps/api/app/cli/seed.py:41-44` can create `dev@example.com` with a null hash.
- `apps/api/alembic/versions/0004_add_ownership_and_due_at_datetime.py:31-35` inserts that passwordless seed user on an empty database.
- `apps/api/tests/test_auth_register_login.py:58-74` currently **expects** the claim path.

Whether production currently has a claimable row is **unverified** (no live DB query). Stage 2 does not change `auth.py` (parallel AUTH agents; full lockdown is **AUTH-02A** / OD-06). Owner runbook: count `password_hash IS NULL` without printing emails or hashes.

### 4.5 OAuth-state JWT satisfies bearer claim checks (SEC-NEW-01) — **confirmed at source; not reproduced over HTTP**

Evidence:

- Access tokens carry `sub`/`iat`/`exp` and no purpose (`auth_passwords.py:40-44`).
- Bearer decode requires those claims only and does not check purpose (`apps/api/app/api/deps.py:44-55`). Issuer/audience apply only when configured.
- Canvas and Google OAuth state JWTs include `purpose`, `sub`, `iat`, `exp` (`canvas_oauth.py:30-38`, `google_oauth.py:34-42`).
- Both fall back to `AUTH_JWT_SECRET` when `INTEGRATIONS_SECRET` is empty (`canvas_oauth.py:24-27`, `google_oauth.py:29-31`). Compose defaults `INTEGRATIONS_SECRET` to empty (`docker-compose.yml:48`).

Stage 2 does not change token validation or signing keys (**AUTH-02A**, **OPS-02**). Reproduce only in an isolated synthetic test under AUTH-02A, never against a live account.

### 4.6 `infra/aws/user-data.sh` is missing — **confirmed**

Evidence:

- `scripts/aws-lightsail-up.ps1:52` and `:130` reference `infra/aws/user-data.sh`.
- `infra/` on main contains only `postgres/pg_hba.conf`.

Stage 2 does not restore the script or rewrite deploy (**OPS-01**; tracker excludes a full deploy rewrite).

### 4.7 S3 incomplete (`boto3` missing) — **confirmed**

Evidence:

- `apps/api/app/services/storage/s3.py:11-15` imports `boto3` at runtime.
- `apps/api/requirements.txt` does not list `boto3`.
- `apps/api/app/api/routes/resources.py:516-517` returns 501 for `s3://` content.
- Deploy sets `STORAGE_BACKEND=local` (`scripts/aws-lightsail-up.ps1:166`). Whether production currently uses local storage is **unverified**.

Stage 2 fix: production profile refuses `STORAGE_BACKEND=s3`. Do not add `boto3` or implement retrieval (**STO-01**; OD-09).

### 4.8 Origin and TestFlight guard — **confirmed keep-as-is**

Evidence:

- `.github/workflows/ios-testflight.yml:15-16` sets `CAP_SERVER_URL: https://54.174.177.206.sslip.io`.
- `.github/workflows/ios-testflight.yml:105-110` rejects a `mystudyflow.app` `CAP_SERVER_URL`.

Stage 2 does not change origin, DNS, or the TestFlight workflow (OD-10).

### 4.9 Canvas cookie / QR — **assessed; not expanded**

Tracker CONTAIN-01 asks whether Canvas cookie/QR are exposed. OD-07/OD-08: authorization is UNKNOWN; keep both paths as-is and unexpanded. Stage 2 does not disable or extend them (**SEC-01**). Gate 0C stays blocked on the TAMU answer.

## 5. Proposed remediation

1. Loopback-bind Compose Postgres/Redis published ports.
2. Pass `AUTH_JWT_TTL_HOURS` through Compose with default 720.
3. Fail closed on production `STORAGE_BACKEND=s3`.
4. Add tests for those three contracts; keep the existing claim test until AUTH-02A.
5. Record remaining risks and owner-only live steps in the runbook.
6. Do not deploy, rotate secrets, probe `54.174.177.206`, or push `ios-v*` tags.

## 6. Test matrix

| ID | Type | Case | Expected |
| --- | --- | --- | --- |
| T-CONTAIN-NET-001 | positive | Compose Postgres ports | published mapping is loopback-only |
| T-CONTAIN-NET-002 | positive | Compose Redis ports | published mapping is loopback-only |
| T-CONTAIN-TTL-001 | positive | Compose API environment | `AUTH_JWT_TTL_HOURS` is passed |
| T-CONTAIN-S3-001 | negative | production profile + `STORAGE_BACKEND=s3` | `create_app` raises |
| T-CONTAIN-S3-002 | regression | production profile + local storage | existing valid prod settings still start |
| T-CONTAIN-S3-003 | regression | non-production + `STORAGE_BACKEND=s3` | startup check does not apply; S3 remains incomplete |
| T-CONTAIN-S3-004 | negative | production storage factory + `STORAGE_BACKEND=s3` | factory raises before importing S3 |
| T-CONTAIN-AUTH-REG | regression | existing register/login/claim tests | assertions unchanged |
| T-CONTAIN-ORIG-001 | inspection | TestFlight workflow | sslip.io URL and `mystudyflow.app` guard remain |
| T-CONTAIN-CI-001 | regression | required CI jobs after CI-01 is on main | jobs execute; no skip/continue-on-error added |

Do not mark unexecuted tests passed. Do not claim live “not exposed” without owner-run evidence.

## 7. Out of scope / deferred

| Item | Package |
| --- | --- |
| Session boot `/auth/me`, 401 recovery | WP-P0-AUTH-01 |
| Disable production claim; reject OAuth-state as bearer; token purpose | WP-P0-AUTH-02A |
| Shorten TTL, refresh, revocation, secure storage | WP-P0-AUTH-03 |
| Private DB/Redis as full OPS rewrite, authenticated `pg_hba`, restore `user-data.sh`, SSH host checks, health-fail deploy, origin cutover | WP-P0-OPS-01 |
| Stable JWT/Postgres secrets; separated OAuth/encryption keys | WP-P0-OPS-02 |
| S3 completion, `boto3`, backup/restore drill | WP-P0-STO-01 |
| Canvas cookie/QR authorization, outbound allowlist | WP-P0-SEC-01 |
| Rate-limit identity, shared bearer fallbacks | WP-P0-SEC-02 |
| CI harness repair | WP-P0-CI-01 (PR #3) |
| Live production changes | Owner runbook only |

## 8. Conflicts with parallel packages

**CI-01 (PR #3)** touches `.github/workflows/ci.yml`, `apps/web/Dockerfile`, Playwright specs, `apps/web/package.json`, `pnpm-lock.yaml`, `docker-compose.yml` (web build arg `API_INTERNAL_BASE_URL` only), and `env.example` (test auth-mode comments).

Ordering:

1. CONTAIN-01 Stage 2 may edit `docker-compose.yml` ports/TTL and `env.example` storage/TTL notes, and must not edit CI workflows or web/e2e files while CI-01 is open.
2. After CI-01 merges to `main`, rebase CONTAIN-01. Keep CI-01’s web build-arg line. Keep CONTAIN-01 loopback/TTL lines.
3. If rebased `ci.yml` pins an exact API test count, update **only** that pin to the new collected count.

**AUTH-\*** may edit `auth.py`, `deps.py`, and auth tests. CONTAIN-01 does not touch those files.

**OPS-\* / STO / SEC / REL** may edit Lightsail scripts, `infra/aws`, `pg_hba.conf`, storage, and deploy docs. CONTAIN-01 does not touch those files. Rebase and resolve carefully before merge.

## 9. Rollback

Revert the Stage 2 commits. Compose returns to all-interface DB/Redis publish and omits TTL pass-through. Production S3 refusal disappears. No data migration. No production rollback is required unless the owner later deployed the candidate.

## 10. Stage 2 acceptance gates

1. Allowlist held.
2. Compose publishes Postgres and Redis on loopback only.
3. Compose passes `AUTH_JWT_TTL_HOURS`.
4. Production profile rejects `STORAGE_BACKEND=s3`.
5. Existing tests and assertions preserved; new tests added, none skipped.
6. sslip.io and TestFlight `mystudyflow.app` guard unchanged.
7. No live-server commands, secret rotation, or `ios-v*` tags.
8. After CI-01 is on main, rebase succeeds and required checks are green.
9. Stage 3 evidence lists commands, counts, SHA, and remaining unverified live items.

## 11. Owner decisions still needed

1. Run the owner runbook on the live host (firewall, listening ports, passwordless-account count, current `.env` names only). This agent will not do that.
2. Do not rerun `scripts/aws-lightsail-up.ps1` until OPS-02 reuses secrets.
3. TAMU unblock/validation of `mystudyflow.app` before leaving sslip.io.
4. TAMU answer on Canvas cookie/QR.
5. AUTH-02A / OPS-01 / OPS-02 / STO-01 remain the durable fixes for claim, token purpose, `pg_hba`, missing user-data, secret reuse, and S3.
