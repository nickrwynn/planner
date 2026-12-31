# WP-P0-AUTH-02A Stage 1 plan — Account-claim lockdown and token-purpose validation

**Status:** Stage 1 plan for implementation  
**Package:** `WP-P0-AUTH-02A`  
**Depends:** `WP-P0-AUTH-01` (merged on `main` at `5e4862a`)  
**Plan base:** latest `main` at branch creation (`5e4862a`)  
**Requirements:** SF-SEC-002  
**Acceptance ID / test ID:** AC-SEC-002 / T-SEC-002  
**This document does not change production, deploy, or secrets.**

## 1. Problem

`POST /auth/register` assigns a password to any existing user whose `password_hash` is null. That claim path is not limited to development. Anyone who knows a passwordless email can take the account and its data (OD-06).

Access tokens carry `sub` / `iat` / `exp` and no purpose. Canvas and Google OAuth-state JWTs include `purpose`, `sub`, `iat`, and `exp`, and they fall back to `AUTH_JWT_SECRET` when `INTEGRATIONS_SECRET` is empty. Bearer validation does not require an access-token purpose, so an OAuth-state JWT can satisfy API authentication when the signing secrets match (SEC-NEW-01). OAuth state is also replayable until it expires.

Key separation belongs to `WP-P0-OPS-02`. This package closes the claim and purpose/replay holes even when secrets still match.

## 2. Exact implementation scope and file allowlist

### In scope

- In the production profile, reject passwordless account claiming on register. Leave the user row and `password_hash IS NULL` unchanged.
- Keep non-production claim behavior so the existing seed-claim test remains valid.
- In the production profile, do not tell a passwordless login attempt to claim the account through register.
- Mint access tokens with `purpose=access`.
- Bearer validation accepts only `purpose=access`. Reject missing purpose, OAuth-state purpose, and any other purpose.
- Reproduce SEC-NEW-01 only in an isolated synthetic HTTP test: mint a Canvas/Google OAuth-state JWT with the shared test secret and present it as a bearer token.
- Make Canvas and Google OAuth state single-use. Persist issued state, consume it on callback, and reject replay.
- Update CI API collection/pass counts for the new tests. Do not drop existing tests.

### Out of scope

- Separating JWT, OAuth-state, and encryption keys (`WP-P0-OPS-02`)
- Refresh tokens, revocation, TTL shortening, secure storage (`WP-P0-AUTH-03`)
- Deleting passwordless rows or setting their passwords
- Canvas cookie/QR expansion
- Production deploy, secret rotation, iOS build bump

### File allowlist

Stage 2 may change only:

- `docs/spec/wp/WP-P0-AUTH-02A_STAGE1_PLAN.md` (this plan)
- `docs/spec/wp/WP-P0-AUTH-02A_STAGE3_EVIDENCE.md`
- `docs/spec/wp/WP-P0-AUTH-02A_OWNER_RUNBOOK.md`
- `apps/api/app/api/routes/auth.py`
- `apps/api/app/api/deps.py`
- `apps/api/app/services/auth_passwords.py`
- `apps/api/app/services/canvas_oauth.py`
- `apps/api/app/services/google_oauth.py`
- `apps/api/app/services/oauth_state_store.py` (new)
- `apps/api/app/models/oauth_state.py` (new)
- `apps/api/app/db/base.py`
- `apps/api/app/api/routes/integrations_canvas.py`
- `apps/api/app/api/routes/integrations_google.py`
- `apps/api/alembic/versions/0030_oauth_states.py` (new)
- `apps/api/tests/test_auth_register_login.py` (production claim assertions only; keep the existing non-production claim test)
- `apps/api/tests/test_auth_bearer.py` (add `purpose=access` to hand-minted access tokens)
- `apps/api/tests/test_auth_session_recovery.py` (add `purpose=access` to the expired-token fixture)
- `apps/api/tests/test_google_drive.py` (OAuth-state persistence)
- `apps/api/tests/test_canvas_and_study_flows.py` (OAuth callback still succeeds once)
- `apps/api/tests/test_auth_claim_lockdown.py` (new)
- `apps/api/tests/test_auth_token_purpose.py` (new)
- `apps/api/tests/test_oauth_state_single_use.py` (new)
- `.github/workflows/ci.yml` (API test-count assertions only)

## 3. Requirement-to-control-to-test matrix

| Requirement | Control | Test |
| --- | --- | --- |
| SF-SEC-002 / OD-06 | Production register cannot claim a passwordless account | T-AUTH-02A-001 |
| SF-SEC-002 / OD-06 | Rejected claim preserves the user row and null password | T-AUTH-02A-002 |
| SF-SEC-002 | Non-production seed claim remains available | T-AUTH-02A-003 |
| SF-SEC-002 | Production passwordless login does not advertise claim | T-AUTH-02A-004 |
| SF-SEC-002 | Access tokens carry `purpose=access` and authenticate | T-AUTH-02A-005 |
| SF-SEC-002 / SEC-NEW-01 | Canvas OAuth-state JWT is rejected as a bearer token | T-AUTH-02A-006 |
| SF-SEC-002 / SEC-NEW-01 | Google OAuth-state JWT is rejected as a bearer token | T-AUTH-02A-007 |
| SF-SEC-002 | Missing or foreign purpose is rejected | T-AUTH-02A-008 |
| SF-SEC-002 | OAuth state succeeds once and fails on replay | T-AUTH-02A-009, T-AUTH-02A-010 |

## 4. Behavior

### Register

```
existing email + password_hash set -> 409
existing email + password_hash null
  production profile -> 409; no password write; no token
  otherwise -> existing claim path
new email -> create user and mint access token
```

### Bearer

```
decode JWT
purpose must equal "access"
sub must resolve to a user
otherwise 401 Invalid bearer token
```

Pre-AUTH-02A access tokens have no purpose and fail closed. AUTH-01 recovery asks the user to sign in again. Do not rotate `AUTH_JWT_SECRET` to force that cutover.

### OAuth state

```
start: mint JWT with purpose, sub, jti, exp; insert oauth_states row
callback: validate JWT; consume jti once; reject missing, expired, or already consumed state
```

## 5. Tests

Add API tests listed above. Keep `test_register_claims_seed_user_without_password`. Keep existing bearer, session-recovery, Canvas OAuth, and Google OAuth tests passing after purpose and single-use changes.

Do not mark unexecuted tests passed. Do not weaken, skip, or delete existing tests.

## 6. Rollback

Revert the package commit. Downgrade Alembic revision `0030` to drop `oauth_states`. No production secret change is required to roll back.

## 7. Follow-on

- `WP-P0-AUTH-02` is retired. Secret stability and key separation live in `WP-P0-OPS-02`.
- `WP-P0-AUTH-03` owns refresh, revocation, TTL, and secure storage after AUTH-02A and OPS-02.
