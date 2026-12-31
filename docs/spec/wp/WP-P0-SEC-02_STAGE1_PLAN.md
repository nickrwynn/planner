# WP-P0-SEC-02 Stage 1 plan

**Status:** Stage 2 implementation in this PR, stacked on `WP-P0-SEC-01`.  
**Depends:** `WP-P0-CI-01`, `WP-P0-AUTH-01`  
**Requirements:** SF-SEC-003, SF-SEC-005

AUTH-01 may still be in flight. Rate-limit identity and bearer fallbacks can land against the current session model.

## 1. Scope

- Stop using unauthenticated `X-User-Id` as a rate-limit identity.
- Fail closed for auth and AI endpoints when Redis is unavailable.
- Add tighter limits for login, register, and AI routes.
- Remove production/bearer shared `NEXT_PUBLIC_*` and server env bearer fallbacks.
- Pin Capacitor navigation to the current sslip.io origin; keep cleartext disabled.
- Make no unsupported privacy/compliance claims.

## 2. File allowlist

- `docs/spec/wp/WP-P0-SEC-02_*.md`
- `apps/api/app/api/middleware/rate_limit.py`
- `apps/api/app/core/config.py`
- `apps/api/tests/test_rate_limit_middleware.py`
- `apps/api/tests/test_sec_browser_native.py`
- `apps/web/lib/api.ts`
- `apps/web/capacitor.config.ts`
- `env.example`

## 3. Tests

| ID | Case | Expected |
| --- | --- | --- |
| T-SEC-040 | spoofed `X-User-Id` does not create a private bucket | same IP shares the limit |
| T-SEC-041 | Redis error on `/auth/login` or `/ai/*` | request denied |
| T-SEC-042 | bearer `getApiHeaders` ignores shared env tokens | session token only |
| T-SEC-043 | Capacitor origin pinned, cleartext false | pass |

Existing rate-limit tests stay. The shared-instance test may still pass because both clients share the TestClient IP.

## 4. Rollback

Revert this package. No data migration.
