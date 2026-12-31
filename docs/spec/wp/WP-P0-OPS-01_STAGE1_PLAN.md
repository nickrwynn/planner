# WP-P0-OPS-01 Stage 1 plan

**Status:** Stage 2 implementation in this PR. Gate 0A remains OPEN until `WP-P0-CI-01` is on `main`. This package does not deploy to the live Lightsail host.  
**Depends:** `WP-P0-CI-01`  
**Pinned runtime baseline:** `9d023630edc930d7c36efb27ffe8c121306d8e6e`  
**Plan format:** [`WP-P0-CI-01_STAGE1_PLAN.md`](WP-P0-CI-01_STAGE1_PLAN.md)  
**Requirements:** SF-SEC-003, SF-OPS-001  
**Owner decisions:** OD-10 (keep sslip.io and the TestFlight `mystudyflow.app` guard)

Production remains NO_GO. This plan does not authorize a live deploy, secret rotation, or origin cutover.

## 1. Pinned identities

| Field | Value |
| --- | --- |
| Repository | `nickrwynn/planner` |
| Runtime baseline | `9d023630edc930d7c36efb27ffe8c121306d8e6e` |
| Spec pack on main | `d16d225` |
| Current public origin | `https://54.174.177.206.sslip.io` |
| Selected future origin | `mystudyflow.app` after TAMU unblock and validation |

## 2. Exact implementation scope and file allowlist

### In scope

- Restore missing `infra/aws/user-data.sh` referenced by the Lightsail script.
- Make clean init and redeploy reproducible from a clean clone.
- Keep the current sslip.io HTTPS origin. Do not switch TestFlight or remove the `mystudyflow.app` guard.
- Enable SSH host-key verification.
- Fail the deploy when health checks fail. Do not print `DEPLOY_OK` after an ignored error.
- Stop writing secret-bearing deploy scripts to world-readable temp paths; restrict `.env` permissions.
- Production Compose overlay: do not publish Postgres/Redis; require password auth in `pg_hba`.
- Bake `API_INTERNAL_BASE_URL=http://api:8000` into the web image at build time.
- Frozen web-image install using `pnpm-lock.yaml`.
- Record rollback as redeploy of the previous git SHA with the same `.env`.
- Gitignore environment-specific `infra/aws/last-deploy.json`.

### Coordination

`WP-P0-CONTAIN-01` may change base `docker-compose.yml` ports, `infra/postgres/pg_hba.conf`, and `AUTH_JWT_SECRET` persistence. This package uses a production overlay and a separate production `pg_hba` so local/dev Compose stays compatible. Secret reuse on redeploy is included here because reproducible redeploy cannot mint a new JWT secret; `WP-P0-OPS-02` still owns key separation.

### File allowlist

- `docs/spec/wp/WP-P0-OPS-01_STAGE1_PLAN.md`
- `docs/spec/wp/WP-P0-OPS-01_STAGE3_EVIDENCE.md`
- `docs/spec/wp/WP-P0-OPS-01_OWNER_RUNBOOK.md`
- `infra/aws/user-data.sh`
- `infra/postgres/pg_hba.prod.conf`
- `docker-compose.yml` (web build arg `API_INTERNAL_BASE_URL` only)
- `docker-compose.prod.yml`
- `apps/web/Dockerfile`
- `scripts/aws-lightsail-up.ps1`
- `scripts/lightsail-remote-deploy.sh`
- `scripts/lightsail-rollback.sh`
- `env.example` / `.env.example` (document prod overlay and origin only)
- `.gitignore`
- `apps/api/tests/test_ops_deploy.py`
- `Makefile` (prod overlay target only)

No auth/session application changes. No live host access. No iOS build bump. No TestFlight origin change.

## 3. Requirement-to-control-to-test matrix

| Requirement | Control | Test |
| --- | --- | --- |
| SF-OPS-001 | Bootstrap script present; clean-clone deploy files exist | T-OPS-010 |
| SF-SEC-003 | Production overlay hides DB/Redis; prod pg_hba is not trust | T-OPS-011 |
| SF-OPS-001 | SSH host verification enabled | T-OPS-012 |
| SF-OPS-001 | Health failure fails deploy; no ignored `DEPLOY_OK` | T-OPS-013 |
| SF-OPS-001 | Canonical current origin remains sslip.io | T-OPS-014 |
| SF-SEC-003 | Web image bakes `/backend` rewrite to `http://api:8000` | T-OPS-015 |
| SF-OPS-001 | Redeploy reuses existing remote `.env` secrets | T-OPS-016 |
| SF-OPS-001 | Rollback script restores previous SHA with same secrets | T-OPS-017 |
| OD-10 | TestFlight `mystudyflow.app` guard unchanged | T-OPS-018 |

## 4. Baseline defects

1. `scripts/aws-lightsail-up.ps1` references missing `infra/aws/user-data.sh`.
2. Deploy regenerates Postgres and JWT secrets on every run and overwrites remote `.env`.
3. SSH/SCP use `StrictHostKeyChecking=no`.
4. Health check is `curl ... \|\| true` then `DEPLOY_OK`.
5. Secret-bearing script is copied to `/tmp/studyflows-remote-deploy.sh`.
6. Every run creates a new CloudFront distribution, splitting public origins away from the TestFlight sslip.io URL.
7. Base Compose publishes Postgres `5432` and Redis `6379`; `pg_hba.conf` is `trust` for all hosts.
8. Web image does not copy the lockfile, installs unfrozen, and does not bake `API_INTERNAL_BASE_URL`. Production `next start` therefore proxies `/backend` to `http://localhost:8000` inside the web container.

## 5. Proposed remediation

- Add Ubuntu 24.04 `user-data.sh` that installs Docker Engine + Compose plugin and writes `/opt/studyflows/.bootstrap-docker-ready`.
- Move remote deploy/rollback into bash scripts invoked over SSH. PowerShell remains the operator entrypoint.
- First SSH uses `StrictHostKeyChecking=accept-new` with a dedicated known_hosts file; later connections use `StrictHostKeyChecking=yes`.
- If remote `/opt/studyflows/.env` exists, reuse `POSTGRES_PASSWORD`, `AUTH_JWT_SECRET`, and other secrets. Generate secrets only on first init.
- Set `PUBLIC_APP_ORIGIN` / CORS / OAuth callbacks to `https://<static-ip>.sslip.io`. Do not create a new CloudFront distribution.
- Terminate TLS on the instance with Caddy for that sslip.io host.
- Health: `curl -fsS` the local `/backend/health` and require HTTP success plus `"status":"ok"`. Nonzero exit fails the deploy.
- Production overlay `docker-compose.prod.yml` used by the Lightsail deploy: no published Postgres/Redis ports; mount `pg_hba.prod.conf`.
- Dockerfile copies `pnpm-lock.yaml`, installs frozen, and accepts build-time `API_INTERNAL_BASE_URL` defaulting to `http://api:8000`.
- Rollback checks out the recorded previous SHA, keeps `.env`, rebuilds, and re-runs the same health gate.

## 6. Test matrix

| ID | Type | Case | Expected |
| --- | --- | --- | --- |
| T-OPS-010 | positive | `infra/aws/user-data.sh` exists and writes the bootstrap marker | file present; marker path matches deploy probe |
| T-OPS-011 | positive | prod overlay + prod pg_hba | no host port publish for 5432/6379; no `trust` in prod hba |
| T-OPS-012 | negative | deploy/rollback scripts | no `StrictHostKeyChecking=no` |
| T-OPS-013 | negative | remote deploy script | health failure exits nonzero; `DEPLOY_OK` only after health |
| T-OPS-014 | positive | origin | sslip.io origin; TestFlight guard retained |
| T-OPS-015 | positive | Dockerfile/Compose | lockfile copied; frozen install; `API_INTERNAL_BASE_URL` build arg `http://api:8000` |
| T-OPS-016 | positive | redeploy path | existing `.env` secrets reused |
| T-OPS-017 | positive | rollback script | previous SHA + same `.env` + health gate |
| T-OPS-018 | regression | iOS TestFlight workflow | `mystudyflow.app` guard still present |
| T-OPS-019 | regression | existing API tests | preserved |

Live Lightsail deploy, certificate issuance, and production rollback are owner-runbook steps and are not executed in this PR.

## 7. Exclusions

- Live server changes at `54.174.177.206`
- Production secret rotation
- Switching origin to `mystudyflow.app`
- Removing the TestFlight origin guard
- JWT/OAuth/encryption key separation (`WP-P0-OPS-02`)
- S3 enablement (`WP-P0-STO-01` keeps local storage as the default)
- Session recovery, claim lockdown, Canvas policy, rate limiting

## 8. Rollback

Revert this package’s commits. Local/dev Compose remains the previous file except the web build-arg addition. No data migration. Production is not changed by merging this PR.

## 9. Stage 2 acceptance gates

1. Clean clone contains every file the Lightsail script references.
2. Production overlay does not publish Postgres or Redis.
3. Production pg_hba requires passwords.
4. SSH host verification is enabled.
5. Failed health checks fail the deploy.
6. Current HTTPS origin remains sslip.io; TestFlight guard remains.
7. Web image bakes `/backend` → `http://api:8000`.
8. Redeploy reuses existing secrets.
9. Rollback path is scripted and documented.
10. Existing tests are preserved.
11. No live deploy was performed.
