# WP-P0-AUTH-02A Stage 3 evidence

**Package:** `WP-P0-AUTH-02A`  
**Plan:** [`WP-P0-AUTH-02A_STAGE1_PLAN.md`](WP-P0-AUTH-02A_STAGE1_PLAN.md)  
**Candidate branch:** `cursor/wp-p0-auth-02a-254e`  
**Plan base:** `5e4862a` (`WP-P0-AUTH-01`)  
**Rebased onto:** `1748967` (`WP-P0-SEC-01`)  
**Evidence date:** 2026-12-31  
**Do not treat unexecuted CI jobs as passed.**

## Changed files

- `docs/spec/wp/WP-P0-AUTH-02A_STAGE1_PLAN.md`
- `docs/spec/wp/WP-P0-AUTH-02A_STAGE3_EVIDENCE.md`
- `docs/spec/wp/WP-P0-AUTH-02A_OWNER_RUNBOOK.md`
- `apps/api/app/api/routes/auth.py`
- `apps/api/app/api/deps.py`
- `apps/api/app/services/auth_passwords.py`
- `apps/api/app/services/canvas_oauth.py`
- `apps/api/app/services/google_oauth.py`
- `apps/api/app/services/oauth_state_store.py`
- `apps/api/app/models/oauth_state.py`
- `apps/api/app/db/base.py`
- `apps/api/app/api/routes/integrations_canvas.py`
- `apps/api/app/api/routes/integrations_google.py`
- `apps/api/alembic/versions/0029_oauth_states.py`
- `apps/api/tests/test_auth_bearer.py`
- `apps/api/tests/test_auth_session_recovery.py`
- `apps/api/tests/test_google_drive.py`
- `apps/api/tests/test_auth_claim_lockdown.py`
- `apps/api/tests/test_auth_token_purpose.py`
- `apps/api/tests/test_oauth_state_single_use.py`
- `.github/workflows/ci.yml`

## Local commands and results

Environment: Linux, Python 3.12.3, Node v24.24.0. No production credentials. Docker was not available in this environment, so the Compose migration job was not executed locally.

| Command | Result |
| --- | --- |
| `python3 -m pytest -q` from `apps/api` | 290 passed after rebase onto `1748967` |
| `python3 -m pytest --collect-only -q` from `apps/api` | 290 tests collected after rebase |
| `python3 scripts/check_migrations.py` from `apps/api` | Migration integrity OK (29 files) |
| `pnpm --filter @planner/web typecheck` | pass |
| `pnpm --filter @planner/web test:session` | 15 passed |

## Test matrix

| ID | Result | Evidence |
| --- | --- | --- |
| T-AUTH-02A-001 | pass | `test_production_register_cannot_claim_passwordless_account` |
| T-AUTH-02A-002 | pass | same test asserts the user row remains and `password_hash` stays null |
| T-AUTH-02A-003 | pass | existing `test_register_claims_seed_user_without_password` plus `test_non_production_register_still_claims_seed_user` |
| T-AUTH-02A-004 | pass | `test_production_passwordless_login_does_not_advertise_claim` |
| T-AUTH-02A-005 | pass | `test_minted_access_token_has_access_purpose_and_authenticates` |
| T-AUTH-02A-006 | pass | `test_canvas_oauth_state_is_rejected_as_bearer` with shared test secret and empty `INTEGRATIONS_SECRET` |
| T-AUTH-02A-007 | pass | `test_google_oauth_state_is_rejected_as_bearer` |
| T-AUTH-02A-008 | pass | `test_missing_or_foreign_purpose_is_rejected` |
| T-AUTH-02A-009 | pass | Canvas and Google single-use parse tests |
| T-AUTH-02A-010 | pass | `test_canvas_oauth_callback_replay_is_rejected` |

Existing tests were preserved. Hand-minted bearer fixtures now include `purpose=access` so they still represent access tokens.

## CI

`main` collected 279 API tests after SEC-01. This package adds 11 tests, so the collection and pass-count assertions are 290. Dev and bearer Playwright discovery counts stay 79 and 6. The OPS-02 dedicated-secret test now passes the persisted OAuth-state `db` argument and still asserts the state is not signed with `AUTH_JWT_SECRET`.

## Migrations

Alembic revision `0029` adds `oauth_states` after CAL-01 revision `0028`. Local chain check passed with a single head `0029`. Compose upgrade/downgrade remains a CI job. Commerce PR #17 also claims revision `0029` for billing, so this candidate stays unmerged until that collision is resolved against the then-current `main` head.

## Acceptance checklist

- Production register cannot claim a passwordless account.
- Rejected claim preserves the existing row.
- Access tokens require `purpose=access`.
- OAuth-state JWTs are rejected as bearer tokens in an isolated synthetic HTTP test.
- OAuth state is single-use.
- Existing tests were not weakened, skipped, or deleted.

## Known limitations

- Non-production register can still claim a passwordless seed user.
- Signing keys are still shared until `WP-P0-OPS-02`.
- Access tokens remain in `localStorage` until `WP-P0-AUTH-03`.
- Pre-AUTH-02A access tokens have no purpose and fail closed. Users sign in again.
- Docker Compose migration upgrade was not run locally.

## Unresolved risks

- Production passwordless-row count is still an owner check.
- Authorized recovery for remaining passwordless accounts is owner-operated; this package does not add a public claim path.

## Release recommendation

Do not deploy from this package. Merge only after required checks pass. Production verification is owner-only; see the runbook.
