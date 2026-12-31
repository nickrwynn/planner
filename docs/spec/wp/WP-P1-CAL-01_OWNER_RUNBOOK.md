# WP-P1-CAL-01 owner runbook

This package does **not** deploy, rotate secrets, or change production.

## After merge, when you choose to release

1. Confirm Gate 0A CI is green on the release SHA.
2. Take a database backup.
3. Deploy the API image built from that SHA so `ortools==9.9.3963` and `protobuf<5` are installed.
4. Run `alembic -c alembic.ini upgrade head` (revision `0027`).
5. Confirm `GET /health` and an authenticated `GET /calendar/state`.
6. Keep the existing manual month calendar; it still reads `tasks`.

## Rollback

1. Redeploy the previous API image with the **same** secrets.
2. `alembic -c alembic.ini downgrade 0025` only if no production calendar proposals must be kept.
3. Existing `tasks` rows are unchanged by this migration.

## Not in this package

- Natural-language calendar UI (WP-P1-CAL-02)
- Production origin cutover
- Canvas cookie/QR changes
