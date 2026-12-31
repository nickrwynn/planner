# WP-P0-CONTAIN-01 owner runbook

**Audience:** Nick Wynn  
**Live origin:** `https://54.174.177.206.sslip.io`  
**This runbook is not executed by the CONTAIN-01 agent.** Do not paste secret values, JWTs, password hashes, or `.env` contents into tickets or chat.

Production remains NO_GO. These steps only assess or contain live exposure. They do not authorize a production deploy of later packages.

## Hard limits

- Do not rotate `AUTH_JWT_SECRET`, `POSTGRES_PASSWORD`, or `INTEGRATIONS_SECRET` as part of this package.
- Do not rerun `scripts/aws-lightsail-up.ps1` until WP-P0-OPS-02 reuses existing secrets. The current script mints new Postgres and JWT secrets on every run (`scripts/aws-lightsail-up.ps1:41-42`, `:151-168`).
- Do not switch TestFlight or DNS to `mystudyflow.app` while TAMU OpenDNS still blocks it. Keep `https://54.174.177.206.sslip.io` and the workflow guard in `.github/workflows/ios-testflight.yml`.
- Do not enable `STORAGE_BACKEND=s3`.
- Do not expand Canvas cookie capture or QR/`mobile_verify`.
- Do not push `ios-v*` tags for this package.

## 1. Confirm Lightsail public ports

From the owner workstation, using existing AWS credentials:

```bash
aws lightsail get-instance-port-states --instance-name studyflows --output json
```

Record only port numbers and `open`/`closed`. Expected current script intent is 22, 80, and 443 open. If 5432 or 6379 is open to the world, close those ports immediately:

```bash
aws lightsail close-instance-public-ports --instance-name studyflows --port-info fromPort=5432,toPort=5432,protocol=tcp
aws lightsail close-instance-public-ports --instance-name studyflows --port-info fromPort=6379,toPort=6379,protocol=tcp
```

Do not close 22/80/443 as part of this check.

## 2. Confirm host listeners without dumping data

SSH with host-key verification. Do not use the deploy script’s `StrictHostKeyChecking=no` path for this assessment if a known_hosts entry already exists.

```bash
sudo ss -lntup | awk '$5 ~ /:5432$|:6379$|:8000$|:3000$|:80$|:443$/ {print $1,$5}'
sudo docker compose --env-file /opt/studyflows/.env -f /opt/studyflows/docker-compose.yml ps
```

Record whether Postgres/Redis listen on `0.0.0.0` or only on the Docker bridge / loopback. Do not print `.env`.

If 5432 or 6379 is published on `0.0.0.0` and the instance firewall is the only control, treat that as exposure until Compose is redeployed with loopback binds or the ports are unpublished. A full private-network rewrite remains WP-P0-OPS-01.

## 3. Confirm passwordless account count

On the API host, count rows only:

```bash
sudo docker compose --env-file /opt/studyflows/.env -f /opt/studyflows/docker-compose.yml exec -T postgres \
  psql -U planner -d planner -c "SELECT COUNT(*) AS passwordless_users FROM users WHERE password_hash IS NULL;"
```

Record the integer count only. If the count is greater than zero, those accounts are claimable through `POST /auth/register` until AUTH-02A. Do not delete the rows. Do not set passwords from this runbook. Preserve account data (OD-06).

## 4. Confirm non-secret production settings

Print **names and non-secret values only**:

```bash
sudo grep -E '^(APP_ENV|APP_RUNTIME_PROFILE|AUTH_MODE|STORAGE_BACKEND|AUTH_JWT_TTL_HOURS|PUBLIC_APP_ORIGIN)=' /opt/studyflows/.env
```

Expected until later packages: `AUTH_MODE=bearer`, `STORAGE_BACKEND=local`, origin still sslip.io or the current live HTTPS origin. If `AUTH_JWT_TTL_HOURS` is absent, the API default remains 720 hours. If `STORAGE_BACKEND=s3`, switch back to `local` only after confirming local files are present; do not enable S3.

## 5. After CONTAIN-01 is merged — optional owner deploy

A merge to `main` does **not** change the live VM. If you choose to recreate Compose on the host:

1. Confirm a current database and file backup exists. STO-01 restore drill is still required before treating local disk as beta-durable.
2. Do **not** run `aws-lightsail-up.ps1`.
3. Update `/opt/studyflows` to the merged SHA without rewriting secrets.
4. Recreate only the Compose services needed for the new port binds.
5. Confirm the app still serves `https://54.174.177.206.sslip.io`.
6. Re-run steps 2 and 4. Record listener addresses and non-secret settings.

If recreate fails, restore the previous Compose file and bring the stack back up with the **existing** `.env`. Do not mint replacement secrets to recover.

## 6. What this runbook does not close

- `pg_hba` `trust` and Redis without AUTH → OPS-01
- JWT/Postgres secret regeneration → OPS-02
- Account-claim lockdown and OAuth-state bearer rejection → AUTH-02A
- Missing `infra/aws/user-data.sh` and deploy health-check ignore → OPS-01
- Incomplete S3 → STO-01; keep local storage
- Session recovery → AUTH-01
- Canvas cookie/QR authorization → SEC-01 / TAMU
