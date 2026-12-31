# WP-P0-OPS-01 owner runbook

These steps are for Nick Wynn. Agents must not run them against `54.174.177.206`.

Production remains NO_GO. Do not rotate production secrets as part of this package. Keep TestFlight on `https://54.174.177.206.sslip.io` and keep the `mystudyflow.app` guard until TAMU unblocks that host and certificates, API routing, OAuth callbacks, and TestFlight are validated.

## Before any future deploy

1. Confirm `WP-P0-CI-01` is on `main` and required checks are green.
2. Confirm this package is merged.
3. From a clean clone, confirm `infra/aws/user-data.sh`, `docker-compose.prod.yml`, and `infra/postgres/pg_hba.prod.conf` exist.
4. Do not run `scripts/aws-lightsail-up.ps1` until you intend to change the live host.

## Future clean init or redeploy (owner only)

1. `aws login`
2. Run `scripts/aws-lightsail-up.ps1` from the repo root.
3. First SSH records the host key in `%TEMP%\lightsail-studyflows-known_hosts`. Later connections require that key.
4. If `/opt/studyflows/.env` already exists, the remote deploy reuses `POSTGRES_PASSWORD` and `AUTH_JWT_SECRET`.
5. Confirm the script prints `DEPLOY_OK https://<static-ip>.sslip.io` only after `/backend/health` returns `"status":"ok"`.
6. Confirm TestFlight still loads the sslip.io origin.

## Rollback (owner only)

1. SSH to the instance with host-key verification enabled.
2. Run `bash /opt/studyflows/scripts/lightsail-rollback.sh` after copying the script if the previous SHA does not contain it: keep `/opt/studyflows/.env`.
3. Confirm `ROLLBACK_OK` and `/backend/health`.
4. Do not mint new JWT or database passwords during rollback.

## Origin cutover (later, owner only)

Do not leave sslip.io or remove the TestFlight guard until:

1. TAMU OpenDNS unblocks `mystudyflow.app`.
2. Certificates, API routing, OAuth callbacks, and TestFlight are validated on that origin.
