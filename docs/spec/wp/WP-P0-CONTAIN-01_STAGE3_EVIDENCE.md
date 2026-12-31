# WP-P0-CONTAIN-01 Stage 3 evidence

**Status:** Stage 2 implemented and rebased onto `main` at `a4c17f4` after WP-P0-CI-01 merged. Local API evidence recorded. Required CI on the rebased SHA is pending. Production remains **NO_GO**.  
**Plan:** [`WP-P0-CONTAIN-01_STAGE1_PLAN.md`](WP-P0-CONTAIN-01_STAGE1_PLAN.md)  
**Owner runbook (not executed):** [`WP-P0-CONTAIN-01_OWNER_RUNBOOK.md`](WP-P0-CONTAIN-01_OWNER_RUNBOOK.md)

Do not treat this document as Gate 0B or live “not exposed” evidence. The live server was not contacted.

## 1. Identities

| Field | Value |
| --- | --- |
| Branch | `cursor/wp-p0-contain-01-a318` |
| Base at branch creation | `d16d22550911ea2f58f08a647f1124c7ab3f58ac` |
| Runtime files verified against | `9d023630edc930d7c36efb27ffe8c121306d8e6e` / current `main` app tree |
| Stage 2 implementation SHA | `e80c4c5dcbc0d397f20a1121efc7a1c9566cdfc1` |
| Live origin | `https://54.174.177.206.sslip.io` (unchanged) |

## 2. Changed-file manifest

Stage 2 files:

- `docker-compose.yml`
- `env.example` (`.env.example` remains a symlink)
- `apps/api/app/main.py`
- `apps/api/app/services/storage/__init__.py`
- `apps/api/tests/test_startup_config.py`
- `apps/api/tests/test_contain_compose.py`
- `docs/spec/wp/WP-P0-CONTAIN-01_STAGE1_PLAN.md`
- `docs/spec/wp/WP-P0-CONTAIN-01_STAGE3_EVIDENCE.md`
- `docs/spec/wp/WP-P0-CONTAIN-01_OWNER_RUNBOOK.md`

Not changed: auth routes, JWT decode, Lightsail script, `pg_hba.conf`, TestFlight workflow, CI workflow (until a post-CI-01 count pin requires it).

## 3. Exposure assessment

| Risk | Repo verdict | Live verdict | Stage 2 action |
| --- | --- | --- | --- |
| Compose publishes 5432/6379; `pg_hba` trust | Confirmed | Unverified; host not probed | Loopback-bind published ports. `pg_hba` deferred to OPS-01 |
| Lightsail regenerates `AUTH_JWT_SECRET` | Confirmed | Not executed | Owner runbook: do not rerun deploy script. OPS-02 |
| Compose omits `AUTH_JWT_TTL_HOURS`; TTL 720h | Confirmed | Unverified effective TTL | Pass TTL through Compose; default stays 720 |
| Account claiming on register | Confirmed | Passwordless-row count unverified | Deferred to AUTH-02A; owner count in runbook |
| OAuth-state JWT passes bearer checks (SEC-NEW-01) | Confirmed at source | HTTP reproduction not run | Deferred to AUTH-02A / OPS-02 |
| `infra/aws/user-data.sh` missing | Confirmed | N/A | Deferred to OPS-01 |
| S3 incomplete; `boto3` missing | Confirmed | Production backend unverified | Production refuses `STORAGE_BACKEND=s3` |
| sslip.io / TestFlight guard | Confirmed keep-as-is | Not changed | No origin or workflow edits |
| Canvas cookie/QR | Present; authorization UNKNOWN | Not expanded | Deferred to SEC-01 / TAMU |

## 4. Local test evidence

Environment: this agent VM, Python 3.12, `apps/api` working directory. Docker is not installed on this VM, so `docker compose config` was not executed here. Compose contract is asserted from `docker-compose.yml` text.

| Command | Result |
| --- | --- |
| `python3 -m pytest -q tests/test_contain_compose.py tests/test_startup_config.py tests/test_auth_register_login.py` | 20 passed |
| `python3 -m pytest --collect-only -q` | 152 tests collected after rebase onto `a4c17f4` |
| `python3 -m pytest -q` | 152 passed after rebase onto `a4c17f4` |
| Bugbot Compose-path finding | Confirmed: container `/app/tests` cannot use `parents[3]`. Finder now walks parents and reads the read-only Compose mount at `/app/docker-compose.yml`. Local suite still 152 passed. |

Baseline collect count on the pre-change tree was 145 in the CI-01 plan. This package adds 7 tests: 3 Compose contract tests and 4 production-storage tests. Existing claim-on-register coverage remains.

Unexecuted here, and not marked passed:

- Required GitHub CI jobs on the candidate SHA
- `docker compose` recreate / loopback listen check
- Any command against `54.174.177.206` or the live origin
- Owner runbook steps

## 5. Acceptance checklist

| Gate | Status |
| --- | --- |
| Allowlist held | Yes, pending final diff after rebase |
| Postgres/Redis published on loopback only | Implemented in Compose; CI Compose jobs still pending |
| `AUTH_JWT_TTL_HOURS` passed | Implemented |
| Production rejects S3 | Implemented; local tests passed |
| Existing tests preserved | Local 152 passed; claim test unchanged |
| Origin / TestFlight guard unchanged | Inspection only |
| No live-server commands, secret rotation, or `ios-v*` tags | Held |
| Rebase after CI-01 merge | Pending |
| Required checks green | Pending; `main` CI is still the pre-CI-01 baseline until PR #3 lands |

## 6. Known limitations and unresolved risks

- Live Postgres/Redis internet exposure is still unverified.
- `pg_hba` remains `trust`; Redis still has no AUTH.
- Deploy still regenerates secrets if the owner reruns the current Lightsail script.
- Account claiming and SEC-NEW-01 remain open.
- `user-data.sh` is still missing.
- S3 remains incomplete and disabled for production.
- Merge to `main` does not change the live VM until the owner deploys without rotating secrets.

## 7. Release recommendation

Do not declare Gate 0B. Do not deploy from this package. After CI-01 is on `main`, rebase, confirm required checks, then merge the repo containment. Owner live assessment stays in the runbook.
