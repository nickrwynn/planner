# WP-P0-OPS-01 Stage 3 evidence

**Package:** WP-P0-OPS-01 — Private infrastructure, reproducible deployment, canonical origin  
**Branch:** `cursor/wp-p0-ops-01-9a0d`  
**Base:** `main` at `d16d225`  
**Live deploy:** not executed  
**Production:** NO_GO

## Tests run

Environment: local Cloud Agent VM, Python 3.12.3, `PYTHONPATH=.` from `apps/api`.

```text
python3 -m pytest -q tests/test_ops_deploy.py
9 passed
```

```text
python3 -m pytest -q
154 passed
```

Baseline collection on this VM before the package was 145 tests. This package adds 9 tests in `tests/test_ops_deploy.py`. No existing tests were skipped, deleted, or weakened.

```text
bash -n infra/aws/user-data.sh
bash -n scripts/lightsail-remote-deploy.sh
bash -n scripts/lightsail-rollback.sh
```

All three syntax checks exited 0.

## Acceptance checklist

| Gate | Result |
| --- | --- |
| `infra/aws/user-data.sh` present | pass (T-OPS-010) |
| Production overlay hides Postgres/Redis ports | pass (T-OPS-011) |
| Production pg_hba requires scram-sha-256 | pass (T-OPS-011) |
| SSH host verification enabled | pass (T-OPS-012) |
| Health failure fails deploy | pass (T-OPS-013) |
| Current origin remains sslip.io | pass (T-OPS-014) |
| TestFlight `mystudyflow.app` guard retained | pass (T-OPS-018) |
| Web image bakes `API_INTERNAL_BASE_URL=http://api:8000` | pass (T-OPS-015) |
| Redeploy reuses existing secrets, including `INTEGRATIONS_SECRET` | pass (T-OPS-016) |
| Same-SHA redeploy keeps the previous rollback target | pass (T-OPS-017) |
| Rollback script keeps `.env` and health gate | pass (T-OPS-017) |
| Existing API tests preserved | pass (154 passed) |

## Not executed

- Live Lightsail init, redeploy, TLS issuance, or rollback on `54.174.177.206`
- Docker Compose production overlay bring-up (Docker is not installed on this VM)
- GitHub Actions required jobs on this SHA (main CI remains red until `WP-P0-CI-01` merges)

## Known limitations

- Base `docker-compose.yml` still publishes local Postgres/Redis ports for development. Production deploys use `docker-compose.prod.yml`. `WP-P0-CONTAIN-01` may also bind those ports to localhost.
- Local `infra/postgres/pg_hba.conf` remains the development trust file. Production uses `pg_hba.prod.conf`.
- `mystudyflow.app` is still the selected future origin and is not activated here.

## Release recommendation

Merge only after `WP-P0-CI-01` is on `main` and this PR’s required checks pass. Do not deploy from this evidence.
