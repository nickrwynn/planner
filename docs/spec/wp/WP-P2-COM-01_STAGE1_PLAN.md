# WP-P2-COM-01 Stage 1 plan

**Status:** Stage 1 plan for implementation  
**Package:** Billing, entitlements, usage accounting  
**Pinned baseline:** `d16d22550911ea2f58f08a647f1124c7ab3f58ac` (`main` after spec pack)  
**Depends (tracker):** Gate 0C, measured cost. Parallel-build instruction: implement against current `main` because those predecessors are not on `main`. Do not wait to start.  
**Governance:** three-stage plan → implementation/verification → evidence  
**This document does not deploy, rotate secrets, or enable live payments.**

## 1. Pinned identities

| Field | Value |
| --- | --- |
| Repository | `nickrwynn/planner` |
| Runtime / docs baseline | `d16d225` |
| Requirements | SF-COM-001, SF-AI-002; related SF-SEC-005, SFAI-012 |
| Owner pricing | ADDENDUM_001 §3, OWNER_DECISIONS |
| Payment mode | config/test only; no live payment keys |

## 2. Exact implementation scope and file allowlist

### In scope

- Approved catalog: Free `$0`; Calendar `$4.99`/mo and `$39.99`/yr; Complete `$8.99`/mo and `$79.99`/yr.
- Permanent limited free tier. Exact AI cap numbers are **not** owner-specified; they are configuration with a TODO.
- 14-day Complete trial, once per user, started server-side.
- Server-authoritative entitlements and AI usage accounting. Client cannot set plan.
- User data remains readable and exportable after downgrade to Free.
- App Store / StoreKit 2 purchase, restore, and entitlement grant path.
- Test-mode signed transactions for CI and local work. Sandbox/production Apple JWS verification fails closed without configured Apple trust material.
- Settings/billing UI showing catalog, trial, current plan, and usage. No live checkout keys.
- Owner runbook for App Store Connect products and later key installation. No production deploy.

### File allowlist

Stage 2 may change only:

- `docs/spec/wp/WP-P2-COM-01_STAGE1_PLAN.md`
- `docs/spec/wp/WP-P2-COM-01_STAGE3_EVIDENCE.md`
- `docs/spec/wp/WP-P2-COM-01_OWNER_RUNBOOK.md`
- `docs/api/README.md` (route group listing only)
- `apps/api/alembic/versions/0026_billing_entitlements.py`
- `apps/api/app/models/subscription.py`, `entitlement.py`, `usage_ledger.py`
- `apps/api/app/db/base.py`
- `apps/api/app/schemas/billing.py`
- `apps/api/app/services/billing.py`, `storekit.py`
- `apps/api/app/api/routes/billing.py`
- `apps/api/app/api/routes/ai.py` (budget check + usage ledger write)
- `apps/api/app/api/routes/auth.py` (start trial on register)
- `apps/api/app/core/config.py`
- `apps/api/app/main.py` (include billing router; production billing-mode guard)
- `apps/api/app/certs/AppleRootCA-G3.pem` (public Apple root, not a secret)
- `apps/api/requirements.txt` (`cryptography` for StoreKit JWS)
- `apps/api/tests/test_billing.py`
- `apps/api/tests/test_migrations_schema.py` (assert new tables/columns exist; do not remove existing asserts)
- `apps/web/app/settings/page.tsx`
- `apps/web/components/billing-panel.tsx`
- `apps/web/lib/billing.ts`
- `apps/web/components/AppNav.tsx` (Settings link only)
- `apps/web/ios/App/App/StoreKitPlugin.swift`
- `apps/web/ios/App/App/BridgeViewController.swift` (register StoreKit plugin)
- `apps/web/ios/App/App/Products.storekit`
- `apps/web/ios/App/App.xcodeproj/project.pbxproj` (add StoreKit plugin sources; **do not** bump build number)
- `env.example`, `.env.example` if present
- `docker-compose.yml` (pass billing env only)

No Canvas cookie/QR changes. No origin/`CAP_SERVER_URL` changes. No iOS build bump. No live keys.

## 3. Requirement-to-control-to-test matrix

| Requirement | Control | Test |
| --- | --- | --- |
| SF-COM-001 | Approved catalog prices and plans | T-COM-001 |
| SF-COM-001 | 14-day Complete trial, once | T-COM-002 |
| SF-COM-001 | Permanent free tier after trial | T-COM-003 |
| SF-COM-001 | Server-authoritative entitlements | T-COM-004 |
| SF-COM-001 | Data export after downgrade | T-COM-005 |
| SF-COM-001 | StoreKit/test transaction grants plan | T-COM-006 |
| SF-COM-001 | Forged/unsigned purchase rejected | T-COM-007 |
| SF-AI-002 | Usage ledger + configurable AI caps | T-AI-002 |
| SF-AI-002 | AI budget bypass rejected | T-AI-002b |
| SF-SEC-005 | No live payment keys; test mode default | T-COM-008 |
| SFAI-012 | Per-user usage accounting | T-SFAI-012 |

## 4. Design

### Catalog and entitlements

Plans: `free`, `calendar`, `complete`. Intervals: `month`, `year`. Trial grants `complete` for 14 days.

Feature flags are derived on the server from the effective plan. Paid AI calendar / analytics features that are not built yet are still represented as entitlement flags so later packages can check them.

### Free-tier caps

```
# TODO: owner has not set exact free-tier AI cap numbers.
BILLING_FREE_AI_REQUESTS_PER_DAY
BILLING_CALENDAR_AI_REQUESTS_PER_DAY
BILLING_COMPLETE_AI_REQUESTS_PER_DAY
```

Placeholder defaults stay in config, documented as unspecified owner values.

### StoreKit

Product IDs (config, overridable):

- `com.studyflows.app.calendar.monthly`
- `com.studyflows.app.calendar.yearly`
- `com.studyflows.app.complete.monthly`
- `com.studyflows.app.complete.yearly`

`BILLING_MODE=test` (default): HMAC test transactions (`sftest.…`) signed with `BILLING_TEST_HMAC_SECRET`.  
`BILLING_MODE=sandbox|production`: verify StoreKit 2 JWS against Apple Root CA G3; missing/invalid JWS fails closed.  
Production profile: test purchases disabled. Catalog, trial, entitlements, export, and cap enforcement still run.

No Stripe/live App Store Connect API keys in this package.

### Trial and existing users

Register starts the 14-day Complete trial. Users without a billing row receive the same trial on first entitlement resolution so current accounts are not locked out.

## 5. Test matrix

| ID | Type | Case | Expected |
| --- | --- | --- | --- |
| T-COM-001 | positive | GET `/billing/catalog` | approved prices and product IDs |
| T-COM-002 | positive | register / first resolve | Complete trial, ~14 days remaining, once only |
| T-COM-003 | positive | expired trial | plan `free`, data still readable |
| T-COM-004 | negative | client PATCH plan | rejected; entitlements unchanged |
| T-COM-005 | positive | GET `/billing/export` on free | user data payload returned |
| T-COM-006 | positive | test StoreKit transaction | Calendar or Complete entitlement |
| T-COM-007 | negative | forged transaction / other user | 400/403; no grant |
| T-COM-008 | negative | test purchase in production profile | rejected |
| T-AI-002 | positive | AI call records usage ledger | row for that user |
| T-AI-002b | negative | free user over daily cap | 402 |
| T-COM-009 | negative | missing bearer on billing | 401 |
| T-COM-010 | regression | existing API tests | still pass |

## 6. Exclusions

- Live App Store Connect API keys, shared secrets, or production charges
- Stripe or other web processors
- Production deploy, secret rotation, iOS build bump, `ios-v*` tags
- Canvas cookie/QR expansion
- Changing sslip.io origin or TestFlight `CAP_SERVER_URL` guard
- Setting final free-tier AI cap numbers
- Weakened or skipped tests

## 7. Rollback

Revert the Stage 2 commits and downgrade Alembic `0026` → `0025`. Billing tables drop. Existing courses/tasks/notes remain. No production data migration in this package.

## 8. Stage 2 acceptance gates

1. Catalog matches approved prices.
2. Trial is 14 days of Complete and cannot be restarted.
3. Free tier remains after trial; caps come from config.
4. Entitlements are server-side; bypass attempts fail.
5. StoreKit/test grants work; forged grants fail.
6. Export works on Free.
7. No live payment keys.
8. Existing tests preserved.
9. Evidence lists commands, counts, and candidate SHA. Unexecuted tests are not marked passed.
