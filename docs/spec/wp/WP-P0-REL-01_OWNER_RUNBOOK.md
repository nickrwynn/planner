# WP-P0-REL-01 owner runbook

Phase 0 stays OPEN. Production and external beta stay NO_GO until Gates 0A–0C are independently cleared.

## Owner-only steps

1. Merge CI-01 only after required checks pass.
2. Rebase and merge remaining P0 PRs in tracker order after their checks pass.
3. Verify live Lightsail exposure without printing secrets.
4. Add production `INTEGRATIONS_SECRET` and `AUTH_OAUTH_STATE_SECRET` without rotating `AUTH_JWT_SECRET`.
5. Run a production-like DB+file restore drill.
6. Obtain TAMU answers on Canvas cookie/QR and `mystudyflow.app` OpenDNS.
7. Keep TestFlight on sslip.io until the new origin is validated.
8. Do not invite external users before Gate 0C.

Agents must not perform live deploys, secret rotation, or `ios-v*` tags.
