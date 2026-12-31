# WP-P0-OPS-02 owner runbook

Agents must not rotate production secrets or edit the live `/opt/studyflows/.env`.

## Future production key introduction (owner only)

1. Confirm OPS-01 and this package are merged, and CI is green.
2. On the live host, if `INTEGRATIONS_SECRET` or `AUTH_OAUTH_STATE_SECRET` is empty, generate new values locally and write them into the existing `.env`. Do not change `AUTH_JWT_SECRET` or `POSTGRES_PASSWORD`.
3. Redeploy with the same JWT and database secrets.
4. Confirm existing Canvas/Google connections still load. Dual-read accepts credentials encrypted with the legacy JWT-derived key.
5. New OAuth connects use the dedicated OAuth-state secret.

Do not print secret values.
