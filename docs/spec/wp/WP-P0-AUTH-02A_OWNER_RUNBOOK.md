# WP-P0-AUTH-02A owner runbook

This package does not deploy, rotate secrets, or change the live server.

After a later owner-approved deploy of the AUTH-02A candidate:

1. Confirm `APP_ENV=production` or `APP_RUNTIME_PROFILE=prod` on the API. The claim lockdown uses the production profile.
2. Count passwordless rows only:

```bash
sudo docker compose --env-file /opt/studyflows/.env -f /opt/studyflows/docker-compose.yml exec -T postgres \
  psql -U planner -d planner -c "SELECT COUNT(*) AS passwordless_users FROM users WHERE password_hash IS NULL;"
```

Record the integer count only. Do not print emails or hashes. Do not delete the rows. Do not set passwords from this runbook.

3. Confirm `POST /auth/register` against a known passwordless email returns 409 and does not mint a token. Use a synthetic check account if one exists; do not claim a real user.
4. Confirm a previously issued access token without `purpose=access` is rejected and the app shows AUTH-01 recovery copy. Users sign in again. Do not rotate `AUTH_JWT_SECRET` for this cutover.
5. Confirm a Canvas or Google connect started before deploy must be restarted. Replayed OAuth state must fail.
6. If passwordless rows remain, recover them only through an owner-authorized path. This package does not add a public claim endpoint.

Secret stability and key separation remain `WP-P0-OPS-02`. Refresh, revocation, and TTL shortening remain `WP-P0-AUTH-03`.
