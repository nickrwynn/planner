# WP-P0-AUTH-01 Stage 3 evidence

**Package:** `WP-P0-AUTH-01`  
**Plan:** [`WP-P0-AUTH-01_STAGE1_PLAN.md`](WP-P0-AUTH-01_STAGE1_PLAN.md)  
**Candidate branch:** `cursor/wp-p0-auth-01-254e`  
**Rebased onto:** `3d6af0e` (`WP-P0-CONTAIN-01`)  
**Evidence date:** 2026-12-31  
**Do not treat unexecuted CI jobs as passed.**

## Changed files

- `docs/spec/wp/WP-P0-AUTH-01_STAGE1_PLAN.md`
- `docs/spec/wp/WP-P0-AUTH-01_STAGE3_EVIDENCE.md`
- `docs/spec/wp/WP-P0-AUTH-01_OWNER_RUNBOOK.md`
- `apps/web/lib/auth.ts`
- `apps/web/lib/api.ts`
- `apps/web/lib/session.ts`
- `apps/web/components/app-shell.tsx`
- `apps/web/app/login/login-form.tsx`
- `apps/web/app/globals.css`
- `apps/web/scripts/test-session.mjs`
- `apps/web/package.json`
- `apps/api/tests/test_auth_session_recovery.py`

## Local commands and results

Environment: Linux, Python 3.12.3, Node v24.24.0. No production credentials.

| Command | Result |
| --- | --- |
| `python3 -m pytest -q tests/test_auth_session_recovery.py tests/test_auth_bearer.py tests/test_auth_register_login.py` | 9 passed |
| `python3 -m pytest -q` from `apps/api` | 151 passed before CONTAIN-01; 158 passed after rebase onto `3d6af0e` |
| Post-rebase `python3 -m pytest -q`, web typecheck, and `test:session` | 158 API tests passed; typecheck passed; 15 session tests passed |
| `pnpm --filter @planner/web typecheck` | pass |
| `pnpm --filter @planner/web lint` | pass; existing hook warnings only |
| `pnpm --filter @planner/web test:session` | 15 passed |
| Local Playwright against Next.js + bearer API | login wall, register, sign out, sign in, wrong password, invalid stored token recovery, mobile recovery layout, Courses navigation without boot flash, non-auth storage event ignored, second auth storage event keeps recovery notice |

## Test matrix

| ID | Result | Evidence |
| --- | --- | --- |
| T-AUTH-01-001 | pass | `test-session.mjs` valid `/auth/me` |
| T-AUTH-01-002 | pass | session unit test + API expired `/auth/me` |
| T-AUTH-01-003 | pass | session unit test + API invalid `/auth/me` |
| T-AUTH-01-004 | pass | session unit test missing token |
| T-AUTH-01-005 | pass | session unit test + API unknown user |
| T-AUTH-01-006 | pass | recovery copy mapping; shell shows `SESSION_RECOVERY_MESSAGE` |
| T-AUTH-01-007 | pass | offline `fetch` keeps token |
| T-AUTH-01-008 | pass | `/auth/me` 503 keeps token |
| T-AUTH-01-009 | pass | `toErrorMessage` maps raw bearer details |
| T-AUTH-01-010 | pass | Canvas 401 detail does not clear session |
| T-AUTH-01-011 | pass | concurrent session 401s clear once |
| T-AUTH-01-012 | pass | stale 401 after new login keeps new token |
| T-AUTH-01-012b | pass | in-flight boot 401 does not clear a newer login |
| T-AUTH-01-012c | pass | tokenless 401 does not clear a later login |
| T-AUTH-01-012d | pass | remote token removal still marks the session invalidated |
| T-AUTH-01-013 | pass | `test_auth_me_accepts_valid_token` |
| T-AUTH-01-014 | pass | `test_auth_me_rejects_missing_token` |
| T-AUTH-01-015 | pass | invalid + expired `/auth/me` tests |
| T-AUTH-01-016 | pass | `test_auth_me_rejects_deleted_user` |
| T-AUTH-01-017 | pass | existing `test_register_login_me_flow` still passes |
| T-AUTH-01-018 | pass | `test_wrong_password_does_not_mint_session` |

Existing `test_register_claims_seed_user_without_password` was preserved.

## CI

After rebase onto `3d6af0e`, `main` expects 152 API tests because `WP-P0-CONTAIN-01` added 7 tests on top of the CI-01 baseline of 145. AUTH-01 adds 6 `/auth/me` and session-recovery API tests, so the collection and pass-count assertions are updated to 158. Existing tests are preserved. Dev and bearer Playwright discovery counts stay 79 and 6.

## Migrations

None.

## Acceptance checklist

- Bearer boot validates `/auth/me` before treating a stored token as signed-in.
- Invalid StudyFlows sessions clear storage and show recovery copy.
- Network/server failure keeps the session and offers retry.
- Canvas 401 does not clear a StudyFlows session.
- Concurrent and stale 401s follow the plan.
- Existing tests were not weakened, skipped, or deleted.

## Known limitations

- Access tokens remain in `localStorage` (OD-04 temporary exception; AUTH-03).
- No refresh or revocation yet (AUTH-03).
- Account claiming is unchanged (AUTH-02A).
- Local UI verification used a sqlite API with Redis down, so the dashboard showed a 503 from dependent data loads after a successful session check. That is an environment limitation, not a session-recovery failure. The signed-in chrome appeared and no raw bearer error was shown.
- GitHub Actions e2e on baseline `main` was restored by `WP-P0-CI-01`.

## Unresolved risks

- Production root cause of the original TestFlight `Invalid bearer token` report is still unproven (secret rotation vs expiry).
- CI evidence is pending the PR run after rebase onto `3d6af0e`.

## Release recommendation

Do not deploy from this package. Merge only after the PR is rebased onto current `main` and required checks pass. Production verification is owner-only; see the runbook.
