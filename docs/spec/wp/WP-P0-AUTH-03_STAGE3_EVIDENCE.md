# WP-P0-AUTH-03 Stage 3 evidence

**Package:** `WP-P0-AUTH-03`  
**Plan:** [`WP-P0-AUTH-03_STAGE1_PLAN.md`](WP-P0-AUTH-03_STAGE1_PLAN.md)  
**Candidate branch:** `cursor/wp-p0-auth-03-254e`  
**Stacked on:** `WP-P0-AUTH-02A`  
**Evidence date:** 2026-12-31  
**Do not treat unexecuted CI jobs as passed.**

## Local commands and results

| Command | Result |
| --- | --- |
| `python3 -m pytest -q` from `apps/api` | 283 passed after rebase onto AUTH-02A/`b1097c6` |
| `python3 scripts/check_migrations.py` from `apps/api` | Migration integrity OK (30 files) |
| `pnpm --filter @planner/web typecheck` | pass |
| `pnpm --filter @planner/web lint` | pass; existing hook warnings only |
| `pnpm --filter @planner/web test:session` | 16 passed |

## Test matrix

| ID | Result | Evidence |
| --- | --- | --- |
| T-AUTH-03-001 | pass | `test_login_issues_refresh_and_short_access_ttl` |
| T-AUTH-03-002 | pass | `test_refresh_rotates_and_rejects_previous_token` |
| T-AUTH-03-003 | pass | reuse revokes the family in the same test |
| T-AUTH-03-004 | pass | `test_logout_revokes_refresh_token` |
| T-AUTH-03-005 | pass | access TTL assertion plus Compose default `1` |
| T-AUTH-03-006 | pass | `T-AUTH-03-006` session unit test |

AUTH-01 session tests were updated for in-memory access tokens and still pass.

## Known limitations

- Native Keychain storage is not added; the iOS WebView uses the HttpOnly refresh cookie on the app origin.
- `WP-P0-OPS-02` key separation is still a separate package.
- Browser e2e for this stacked candidate has not been re-run locally.

## Release recommendation

Do not deploy from this package. Open against `main` only after AUTH-02A merges. Production verification is owner-only.
