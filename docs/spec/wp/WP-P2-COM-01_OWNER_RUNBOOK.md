# WP-P2-COM-01 owner runbook

Production remains **NO_GO**. This package does not deploy, rotate secrets, or install live payment keys.

## What landed in code

- Server catalog with approved prices: Calendar `$4.99`/`$39.99`, Complete `$8.99`/`$79.99`.
- 14-day Complete trial, then permanent Free.
- Free-tier AI caps are configuration. Exact numbers are still an owner TODO:
  - `BILLING_FREE_AI_REQUESTS_PER_DAY`
  - `BILLING_CALENDAR_AI_REQUESTS_PER_DAY`
  - `BILLING_COMPLETE_AI_REQUESTS_PER_DAY`
- StoreKit 2 client plugin and server entitlement grant.
- Default `BILLING_MODE=test`. Test purchases are rejected in the production profile.

## Owner-only steps (do not do these from the build agent)

1. Set the final free-tier AI cap numbers in environment config.
2. In App Store Connect, create auto-renewable subscriptions:
   - `com.studyflows.app.calendar.monthly` — `$4.99`
   - `com.studyflows.app.calendar.yearly` — `$39.99`
   - `com.studyflows.app.complete.monthly` — `$8.99`
   - `com.studyflows.app.complete.yearly` — `$79.99`
3. Add a 14-day introductory offer on Complete if Apple-side trial display is required. Server trial is already 14 days of Complete.
4. When ready for sandbox: set `BILLING_MODE=sandbox`. Keep live keys out of git.
5. When ready for production charges: set `BILLING_MODE=production` only after Gate 0C and a separate release decision.
6. Do not point TestFlight at a new origin in this package. Keep sslip.io and the existing `CAP_SERVER_URL` guard.
7. Do not bump the iOS build number as part of this package. A later TestFlight build is an owner release step.

## Rollback

Redeploy the previous git SHA with the **same** `.env` secrets. If `0027` must be undone: `alembic downgrade 0026`. That drops billing tables only.
