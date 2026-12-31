# WP-P0-AUTH-03 owner runbook

This package does not deploy, rotate secrets, or change the live server.

After a later owner-approved deploy of the AUTH-03 candidate:

1. Confirm Compose passes `AUTH_JWT_TTL_HOURS` and the effective access TTL is 1 hour unless an owner override is set.
2. Sign in and confirm the browser does not store `aos_access_token` in `localStorage`.
3. Reload the app and confirm the HttpOnly refresh cookie restores the session.
4. Sign out and confirm the previous refresh cookie can no longer mint an access token.
5. Confirm an expired access token refreshes without showing raw bearer errors.
6. Do not rotate `AUTH_JWT_SECRET` as part of this check.

Key separation remains `WP-P0-OPS-02`.
