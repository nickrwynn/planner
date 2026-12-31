# WP-P0-AUTH-03 Stage 1 plan — Secure session lifecycle

**Status:** Stage 1 plan for implementation  
**Package:** `WP-P0-AUTH-03`  
**Depends:** `WP-P0-AUTH-01`, `WP-P0-AUTH-02A`, `WP-P0-OPS-02`  
**Stack base:** `WP-P0-AUTH-02A` (`cursor/wp-p0-auth-02a-254e`) until that PR merges  
**Requirements:** SF-SEC-002  
**Acceptance ID / test ID:** AC-SEC-002 / T-SEC-002  
**This document does not change production, deploy, or secrets.**

## 1. Problem

Access tokens live for 720 hours in `localStorage`. Logout only clears the browser copy. There is no refresh rotation and no server revoke. OD-04 allows `localStorage` only as a temporary exception. OD-05 shortens access-token lifetime after refresh and revocation exist, and Compose already propagates `AUTH_JWT_TTL_HOURS`.

## 2. Exact implementation scope and file allowlist

### In scope

- Issue a rotating refresh token with register and login.
- Store only a hash of the refresh token. Rotate on use. Reuse of a rotated token revokes the family.
- `POST /auth/refresh` and `POST /auth/logout`.
- Set the refresh token as an HttpOnly cookie. Keep returning tokens in JSON for API tests and non-browser clients.
- Shorten the default access-token TTL from 720 hours to 1 hour.
- Keep access tokens in memory in the web shell. Do not persist access or refresh tokens in `localStorage`.
- Boot restores a session from the refresh cookie. A 401 tries refresh once before AUTH-01 recovery.
- Sign-out revokes the server session and clears the cookie.
- Update AUTH-01 session tests and bearer e2e helpers to the new storage model without dropping coverage.

### Out of scope

- Key separation (`WP-P0-OPS-02`)
- Production deploy, secret rotation, iOS build bump
- Native Keychain plugin work that would require an iOS rebuild
- Password recovery and email verification

### File allowlist

- `docs/spec/wp/WP-P0-AUTH-03_STAGE1_PLAN.md`
- `docs/spec/wp/WP-P0-AUTH-03_STAGE3_EVIDENCE.md`
- `docs/spec/wp/WP-P0-AUTH-03_OWNER_RUNBOOK.md`
- `apps/api/app/core/config.py`
- `apps/api/app/services/auth_passwords.py`
- `apps/api/app/services/auth_sessions.py` (new)
- `apps/api/app/models/refresh_session.py` (new)
- `apps/api/app/db/base.py`
- `apps/api/app/api/routes/auth.py`
- `apps/api/alembic/versions/0031_refresh_sessions.py` (new)
- `apps/api/tests/test_auth_session_lifecycle.py` (new)
- `apps/api/tests/test_contain_compose.py` (TTL default assertion only)
- `apps/api/tests/test_sec_browser_native.py` (keep the no-shared-env-token assertions; point the session-token check at in-memory `getStoredAccessToken`)
- `apps/web/lib/auth.ts`
- `apps/web/lib/api.ts`
- `apps/web/lib/session.ts`
- `apps/web/app/login/login-form.tsx`
- `apps/web/components/app-shell.tsx`
- `apps/web/components/AppNav.tsx`
- `apps/web/scripts/test-session.mjs`
- `apps/web/e2e/auth-bearer.spec.ts`
- `docker-compose.yml`
- `env.example`
- `.env.example`
- `.github/workflows/ci.yml` (API test-count assertions only)

## 3. Requirement-to-control-to-test matrix

| Requirement | Control | Test |
| --- | --- | --- |
| SF-SEC-002 | Login issues access + refresh | T-AUTH-03-001 |
| SF-SEC-002 | Refresh rotates and old refresh fails | T-AUTH-03-002 |
| SF-SEC-002 | Reuse of a rotated refresh revokes the family | T-AUTH-03-003 |
| SF-SEC-002 | Logout revokes refresh | T-AUTH-03-004 |
| SF-SEC-002 | Access TTL default is 1 hour | T-AUTH-03-005 |
| SF-SEC-002 / OD-04 | Web shell does not persist bearer tokens in `localStorage` | T-AUTH-03-006 |
| SF-SEC-001 | AUTH-01 recovery still holds after refresh failure | existing session tests |

## 4. Behavior

```
login/register -> short access JWT + refresh cookie/body
access expired -> POST /auth/refresh -> new access + rotated refresh
refresh reuse -> revoke family
logout -> revoke presented refresh, clear cookie
```

## 5. Rollback

Revert the package commit and downgrade Alembic revision `0031`. Restore the 720-hour TTL default if needed.

## 6. Follow-on

OPS-02 still owns stable secrets and key separation. Native Keychain storage can follow without changing this API contract.
