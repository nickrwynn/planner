# I. Security and production readiness plan

**Master spec:** [`MASTER_SPEC.md`](MASTER_SPEC.md) §§63–69, 89  
**Baseline SHA:** `9d02363`  
**This document does not change code.**

Phase 0 exit requires a security-reviewed foundation. Several items below are currently open.

## 1. Immediate authentication issue (spec §63)

See also [`A_CURRENT_STATE_AUDIT.md`](A_CURRENT_STATE_AUDIT.md) §8.

**Symptom contract in code (screenshot not available):**

- Shell considers the user signed in when `localStorage.aos_access_token` exists (`app-shell.tsx`).
- No `/auth/me` check on boot.
- API invalid/expired/wrong-secret JWTs return HTTP 401 `Invalid bearer token` (`deps.py`).
- Dashboard and Canvas status render that `detail` string (`page.tsx`, `canvas-connect-panel.tsx`).
- 401 does not clear the session.

**Leading hypothesis:** persisted WebView JWT signed with a previous `AUTH_JWT_SECRET`. `scripts/aws-lightsail-up.ps1` generates a new JWT secret on every run and writes `.env`. Secondary: 30-day expiry with no refresh.

**Proposed fix:** WP-P0-AUTH-01 and WP-P0-AUTH-02. Confirm with production deploy history and redacted token `exp`/signature check. Do not log raw tokens.

Ordinary users must see sign-in/recovery guidance, not raw bearer errors (spec §63).

## 2. Known risks requested for this plan

### 2.1 JWT in localStorage, no revoke

- **Evidence:** `apps/web/lib/auth.ts` keys `aos_access_token` / `aos_auth_user`. Logout only clears localStorage. No session table. TTL default 720 hours.
- **Impact:** XSS or WebView compromise yields a long-lived bearer token. Stolen tokens remain valid until expiry.
- **Plan:** short-lived access tokens; refresh rotation; server revoke; consider httpOnly cookies for web and Keychain for native; CSP tightening after auth storage changes.
- **Tests:** invalid, expired, revoked sessions (spec §89).

### 2.2 Account claiming on register

- **Evidence:** `auth.py` register: if email exists and `password_hash` is null, set password and return a token. Seed user `dev@example.com` can be created without a password (`deps.py` dev bootstrap, `cli/seed.py`). Test `test_register_claims_seed_user_without_password` currently **expects** this.
- **Impact:** anyone who knows or guesses a passwordless email can take that account and its data.
- **Plan:** disable claim in production; require an out-of-band claim or delete passwordless rows; never auto-create users in bearer mode (already true).
- **Tests:** account claiming negative tests (spec §89).

### 2.3 Canvas cookie / QR auth

- **Evidence:** `POST /integrations/canvas/session` stores `canvas_session`. iPad `CanvasLoginPlugin` captures the cookie after `/users/self`. QR path calls `mobile_verify.json` with a Canvas iPhone User-Agent and uses returned `client_id`/`client_secret` (`canvas_qr_login.py`).
- **Impact:** session cookies expire and are not a durable grant; QR path impersonates the official mobile app and may violate Canvas terms. Spec §54: do not expand unofficial credential handling without authorization and policy review.
- **Plan:** owner decision; prefer institution OAuth developer keys; keep PAT as advanced fallback; treat cookie capture as a documented temporary path if the owner accepts residual risk for TAMU Duo.
- **Tests:** unauthorized integration access.

### 2.4 S3 501 / boto3 missing

- **Evidence:** `resources.py` content GET returns 501 for `s3://`. `s3.py` imports boto3 at runtime. `requirements.txt` has no boto3.
- **Impact:** enabling `STORAGE_BACKEND=s3` cannot serve PDFs; uploads may fail at import.
- **Plan:** WP-P0-STO-01. Do not switch production to S3 until read/write/delete/recovery work.

### 2.5 Lightsail missing `user-data.sh`

- **Evidence:** `scripts/aws-lightsail-up.ps1` lines 52 and 130 reference `infra/aws/user-data.sh`. Repo `infra/` contains only `postgres/pg_hba.conf`.
- **Impact:** clean-clone deploy cannot create/bootstrap the instance as scripted.
- **Plan:** restore the missing script or rewrite deploy; stop writing secrets into git-adjacent `infra/aws/last-deploy.json` without ignore rules.

### 2.6 CI `api_tests` ModuleNotFoundError `app`

- **Evidence:** CI run `52936071903` job `api_tests`; local reproduction with the `pytest` console script. `python -m pytest` from `apps/api` collected 145 tests. API Docker image sets `PYTHONPATH=/app`, which is why `api_tests_postgres` still passes.
- **Plan:** WP-P0-CI-01 — set `PYTHONPATH=apps/api` or run `python -m pytest`, and/or add pytest `pythonpath`.

### 2.7 CI e2e only in AUTH_MODE=dev

- **Evidence:** `.github/workflows/ci.yml` `AUTH_MODE=dev docker compose ... up`. Playwright specs never log in. Spec §89 requires production-mode auth e2e.
- **Additional current failure:** e2e job on this SHA died at `playwright install` because Playwright 1.59.1 does not support `ubuntu26.04-x64`.
- **Plan:** pin Playwright and runner image; add bearer login e2e.

### 2.8 Exposed Postgres / Redis ports

- **Evidence:** `docker-compose.yml` publishes `${POSTGRES_PORT}:5432` and `${REDIS_PORT}:6379`. `pg_hba.conf` is `trust` for `0.0.0.0/0`. Lightsail script opens 22/80/443 publicly, not 5432/6379, **if** the host firewall stays that way. Compose on a public VM would still bind DB ports on the instance.
- **Plan:** production profile must not publish DB/Redis; require passwords even on private Docker networks; do not use `trust` outside local dev.

## 3. Additional findings

| Risk | Evidence | Plan |
| --- | --- | --- |
| Custom integration crypto | `secret_crypto.py` HMAC stream cipher, comment “solo/dev”; key falls back to JWT secret or `dev-integrations-secret` | Standard AEAD; dedicated `INTEGRATIONS_SECRET`; dual-read migrate |
| Rate limit fail-open | `rate_limit.py` returns True on Redis errors | Fail closed on auth and credential endpoints |
| CSP `unsafe-inline` | `next.config.mjs` | Nonce-based CSP when feasible |
| Production JWT default in Compose | `AUTH_JWT_SECRET:-change-me` | Prod profile already rejects weak secrets **if** `APP_ENV`/`APP_RUNTIME_PROFILE` is prod |
| Dead-letter replay | any authenticated owner | acceptable for single-user jobs; add admin later |
| Prompt injection | Ask concatenates chunk text; Cursor agent | delimit untrusted sources; tool allowlist already partly prompted |
| iOS remote WebView | `capacitor.config.ts` | treat host XSS as full compromise; pin origin |
| Local disk durability | `STORAGE_BACKEND=local`, `./data` mount | backups + restore drill |
| Split public origins | sslip.io vs CloudFront vs mystudyflow.app docs | one production origin |
| Secret regeneration | Lightsail script always `New-AppSecret` | reuse existing remote `.env` |
| No password reset / email verify | auth routes | required before broader beta |
| Register/login error copy | login reveals whether email exists | consider generic errors later |

## 4. Remediation order

1. CI signal (cannot verify later security tests otherwise).
2. Auth recovery + stable signing secrets (current TestFlight-class failure).
3. Account-claim lockdown.
4. Deploy completeness, private DB/Redis, origin consistency.
5. Storage completeness or explicit local-disk backup.
6. Canvas policy + AEAD.
7. Refresh/revoke, password recovery, CSP, rate-limit fail-closed.
8. AI injection hardening and cost limits before paid usage.

## 5. Production readiness checklist (Phase 0)

- [ ] CI `api_tests` and e2e execute
- [ ] Bearer e2e for login and expired token
- [ ] `/auth/me` session recovery
- [ ] Stable JWT and integrations secrets across deploy
- [ ] Passwordless claim disabled in production
- [ ] Postgres/Redis not publicly reachable
- [ ] Lightsail/bootstrap files present
- [ ] Backup restore drill recorded
- [ ] Resource read path works for the chosen storage backend
- [ ] Canvas auth policy accepted by owner
- [ ] User-facing auth errors are non-raw
- [ ] Privacy review started (no compliance claims)

## 6. Security test requirements (spec §89)

Cross-user resources/calendar/paths; invalid/expired/revoked tokens; refresh misuse; password recovery; account claiming; unauthorized integrations; prompt injection; upload validation; path traversal (local FS already has a containment check); rate limiting; secret leakage; native bridge authorization; later billing/AI budget bypass; data export; account deletion.

Run these in production-mode authentication, not only `AUTH_MODE=dev`.
