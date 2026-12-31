# WP-P0-AUTH-01 Stage 1 plan — Session validation and recovery

**Status:** Stage 1 plan for implementation  
**Package:** `WP-P0-AUTH-01`  
**Depends:** `WP-P0-CI-01` (implementation may proceed against current `main`; merge waits until CI-01 is on `main` and required checks pass)  
**Pinned runtime baseline:** `9d023630edc930d7c36efb27ffe8c121306d8e6e`  
**Plan base:** latest `main` at branch creation  
**Requirements:** SF-SEC-001  
**Acceptance ID / test ID:** AC-SEC-001 / T-SEC-001  
**This document does not change production, deploy, or secrets.**

## 1. Problem

The web shell treats any non-empty `localStorage.aos_access_token` as a signed-in session. It never calls `GET /auth/me`. API bearer failures return `Invalid bearer token`, `Missing bearer token`, or `Unknown user`. The dashboard and Canvas panel render that raw `detail`. A 401 does not clear the stored session. TestFlight users can therefore look signed in while the workspace is unusable.

Canvas integration routes can also return HTTP 401 when Canvas itself rejects a credential. Those responses are not StudyFlows session failures.

## 2. Exact implementation scope and file allowlist

### In scope

- On bearer-mode boot, validate a stored token with `GET /auth/me`.
- Valid session: load the authenticated workspace and refresh the stored user from `/auth/me`.
- Invalid, expired, missing, or unknown-user session: clear the StudyFlows session and ask the user to sign in.
- Temporary network or server failure: keep the stored session and show a recoverable connection error with retry.
- Map raw bearer-token API details to recovery copy. Ordinary users must not see `Invalid bearer token`.
- A StudyFlows session 401 (`Missing bearer token`, `Invalid bearer token`, `Unknown user`) clears the session.
- A Canvas (or other integration) 401 whose detail is not a StudyFlows session failure must not destroy the StudyFlows session.
- Concurrent session 401s clear the session once.
- A stale 401 that returns after a newer login must not clear the new session.
- Incorrect login credentials remain a login-form error and do not invent a session.

### File allowlist

Stage 2 may change only:

- `docs/spec/wp/WP-P0-AUTH-01_STAGE1_PLAN.md` (this plan)
- `docs/spec/wp/WP-P0-AUTH-01_STAGE3_EVIDENCE.md`
- `docs/spec/wp/WP-P0-AUTH-01_OWNER_RUNBOOK.md` (owner-only production steps; no live deploy in this package)
- `apps/web/lib/auth.ts`
- `apps/web/lib/api.ts`
- `apps/web/lib/session.ts` (new)
- `apps/web/components/app-shell.tsx`
- `apps/web/app/login/login-form.tsx` (recovery notice only)
- `apps/web/app/globals.css` (session-check / recovery notice only)
- `apps/web/scripts/test-session.mjs` (new; session classification and recovery tests)
- `apps/web/package.json` (add a session unit-test script only)
- `apps/api/tests/test_auth_session_recovery.py` (new)

No CI workflow rewrite, no account-claim change, no token-purpose change, no refresh tokens, no secret rotation, no Canvas cookie/QR expansion, no production deploy, no iOS build bump.

## 3. Requirement-to-control-to-test matrix

| Requirement | Control | Test |
| --- | --- | --- |
| SF-SEC-001 | Boot validates stored session with `/auth/me` | T-AUTH-01-001 |
| SF-SEC-001 | Invalid / expired / missing token and deleted user clear the session | T-AUTH-01-002 … T-AUTH-01-006 |
| SF-SEC-001 | Network or server failure does not destroy the session | T-AUTH-01-007, T-AUTH-01-008 |
| SF-SEC-001 | Raw bearer details are not shown to users | T-AUTH-01-009 |
| SF-SEC-001 | Canvas 401 does not always destroy the StudyFlows session | T-AUTH-01-010 |
| SF-SEC-001 | Concurrent 401s and stale 401s after a new login | T-AUTH-01-011, T-AUTH-01-012 |
| SF-SEC-001 | `/auth/me` accepts a valid token and rejects bad tokens | T-AUTH-01-013 … T-AUTH-01-016 |

## 4. Session state machine

```
boot
  no stored token -> signed out (login)
  stored token -> GET /auth/me
    200 -> signed in; persist user from /auth/me
    401 -> clear session; sign-in recovery copy
    network / 5xx / non-JSON -> keep session; recoverable connection error
```

Authenticated API calls:

- StudyFlows session 401 -> clear session if the request still belongs to the current session generation
- Other 401 (Canvas authorization, and similar) -> surface a non-raw error; keep the StudyFlows session
- Network failure -> keep the StudyFlows session

## 5. Test matrix

| ID | Type | Case | Expected |
| --- | --- | --- | --- |
| T-AUTH-01-001 | positive | stored token + `/auth/me` 200 | authenticated; stored user updated |
| T-AUTH-01-002 | negative | expired token | `/auth/me` 401; session cleared |
| T-AUTH-01-003 | negative | invalid signature / malformed token | `/auth/me` 401; session cleared |
| T-AUTH-01-004 | negative | missing token | signed out; login wall |
| T-AUTH-01-005 | negative | deleted / unknown user | `/auth/me` 401 `Unknown user`; session cleared |
| T-AUTH-01-006 | negative | `/auth/me` 401 after boot | login recovery copy; no raw bearer text |
| T-AUTH-01-007 | negative | offline startup (`fetch` throws) | session kept; recoverable connection error |
| T-AUTH-01-008 | negative | `/auth/me` 503 | session kept; recoverable connection error |
| T-AUTH-01-009 | positive | `toErrorMessage` on raw bearer details | recovery copy only |
| T-AUTH-01-010 | negative | Canvas 401 with Canvas detail | StudyFlows session kept |
| T-AUTH-01-011 | negative | concurrent StudyFlows session 401s | session cleared once |
| T-AUTH-01-012 | negative | 401 from an older session after a new login | new session kept |
| T-AUTH-01-013 | positive | API `/auth/me` with valid token | 200 and user identity |
| T-AUTH-01-014 | negative | API `/auth/me` missing token | 401 |
| T-AUTH-01-015 | negative | API `/auth/me` invalid or expired token | 401 |
| T-AUTH-01-016 | negative | API `/auth/me` deleted user | 401 `Unknown user` |
| T-AUTH-01-017 | regression | existing register/login/`/auth/me` flow | unchanged success path |
| T-AUTH-01-018 | negative | wrong password | 401; no session minted |

Do not mark unexecuted tests passed. Do not weaken, skip, or delete existing tests. `test_register_claims_seed_user_without_password` stays until AUTH-02A.

## 6. Exclusions

- Account-claim lockdown and OAuth-state purpose checks (`WP-P0-AUTH-02A`)
- Stable secrets and key separation (`WP-P0-OPS-02`)
- Refresh rotation, revocation, TTL shortening, secure storage (`WP-P0-AUTH-03`)
- CI harness repair (`WP-P0-CI-01`)
- Production deploy, live-server changes, secret rotation
- Canvas cookie/QR expansion

## 7. Rollback

Revert the AUTH-01 commits. The shell returns to treating any stored token as signed-in. No data migration.

## 8. Owner-only steps

None required to land the code. After a later owner-approved deploy, the owner should confirm TestFlight boot with a stale token shows sign-in recovery instead of `Invalid bearer token`. This package does not deploy.

## 9. Stage 2 acceptance gates

1. Bearer boot calls `/auth/me` before treating the user as signed in.
2. Invalid sessions clear storage and show recovery copy.
3. Network/server failure keeps the session and offers retry.
4. Canvas 401 does not clear a still-valid StudyFlows session.
5. Concurrent and stale 401s are handled as specified.
6. Existing tests remain; new tests cover the matrix above.
7. No production deploy and no secret changes.
