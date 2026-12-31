# WP-P2-COM-01 Stage 3 evidence

**Package:** Billing, entitlements, usage accounting  
**Branch:** `cursor/wp-p2-com-01-172b`  
**Baseline:** `1748967998668cbb35da808f19c2c24716355566`  
**Plan:** [`WP-P2-COM-01_STAGE1_PLAN.md`](WP-P2-COM-01_STAGE1_PLAN.md)  
**Date:** 2026-12-31

Implementation commit before this evidence SHA stamp: `3e0e4bfc2f3b798fde868094168c23ba673efbdc`. The PR head SHA is the candidate after this evidence update.

## Commands and results

| Command | Result |
| --- | --- |
| `python3 -m pytest -q` in `apps/api` | **303 passed** |
| `python3 scripts/check_migrations.py` in `apps/api` | Migration integrity OK (29 files, single head `0029`) |
| `python3 ../../scripts/check_web_api_contracts.py` from `apps/api` | Web/API contract check OK |
| `pnpm lint` | passed (existing hook warnings only) |
| `pnpm --filter @planner/web typecheck` | passed |
| `pnpm --filter @planner/web build` | passed; `/settings` route emitted |
| Local Playwright billing walkthrough against `next dev` + SQLite API | passed: trial Complete, approved prices, Calendar test purchase, export, restore |

## Acceptance checklist

| ID | Result |
| --- | --- |
| T-COM-001 catalog prices | passed (`test_catalog_uses_approved_prices`) |
| T-COM-002 14-day Complete trial, once | passed |
| T-COM-003 expired trial → Free; data kept | passed |
| T-COM-004 client cannot write plan | passed |
| T-COM-005 export on Free | passed |
| T-COM-006 test StoreKit grant | passed |
| T-COM-007 forged / cross-user transaction | passed |
| T-COM-008 production profile rejects test purchase | passed |
| T-AI-002 usage remaining reported | passed |
| T-AI-002b free-tier AI cap returns 402 | passed |
| T-COM-009 bearer required for entitlements | passed |
| Existing API tests | 303 passed; none skipped or deleted |

## Local UI notes

The Settings billing panel showed Complete trial, then Calendar after a test purchase. Dashboard heading and Calendar still loaded.

Local `/health` returned 503 because this environment had no Redis. That is outside this package and did not block billing.

## Not executed here

- GitHub Actions jobs on the candidate SHA (record after CI reports)
- Docker Compose migration upgrade/downgrade (Docker is not installed on this VM)
- iOS compile / StoreKit sandbox purchase on a device
- Live App Store keys (intentionally unused)

Do not mark unexecuted checks passed.

## Known limitations

- Free-tier AI cap numbers remain owner TODOs; placeholders are 8 / 40 / 200 requests per day.
- `BILLING_MODE=test` is the default. Production profile rejects test purchases.
- Sandbox/production StoreKit JWS verification fails closed without a valid Apple-rooted signature.
- No live payment keys, production deploy, secret rotation, or iOS build bump.

## Release recommendation

Ready for review. Do not merge until required checks pass. Do not deploy. Owner steps are in [`WP-P2-COM-01_OWNER_RUNBOOK.md`](WP-P2-COM-01_OWNER_RUNBOOK.md).
