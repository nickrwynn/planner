# I. Security and production readiness plan

**Master spec:** [`MASTER_SPEC.md`](MASTER_SPEC.md) §§63–69, 89  
**Amendments:** [`ADDENDUM_001.md`](ADDENDUM_001.md), [`ADDENDUM_002.md`](ADDENDUM_002.md)  
**Baseline SHA:** `9d02363`  
**This document does not change code.**

Phase 0 is **not cleared**. External beta and commercial production are **NO_GO**. Several items below are currently open. Unresolved critical exposures must be remediated or the affected capability disabled; they are not acceptable ordinary beta limitations.

## 1. Immediate authentication issue (spec §63)

See also [`A_CURRENT_STATE_AUDIT.md`](A_CURRENT_STATE_AUDIT.md) §8.

**Symptom contract in code (screenshot not available):**

- Shell considers the user signed in when `localStorage.aos_access_token` exists (`app-shell.tsx`).
- No `/auth/me` check on boot.
- API invalid/expired/wrong-secret JWTs return HTTP 401 `Invalid bearer token` (`deps.py`).
- Dashboard and Canvas status render that `detail` string (`page.tsx`, `canvas-connect-panel.tsx`).
- 401 does not clear the session.

**Confirmed:** invalid tokens leave the UI looking signed in; the Lightsail script regenerates signing secrets.  
**Not proven:** that a secret change caused the specific TestFlight failure.

**Proposed fix:** WP-P0-AUTH-01 for session recovery; WP-P0-OPS-02 for stable/separated secrets; WP-P0-AUTH-03 for refresh/revocation. Confirm with production deploy history and redacted token `exp`/signature check. Do not log raw tokens.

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
- **Plan:** OD-07/OD-08 as amended 2026-12-31. Institutional authorization is UNKNOWN; Nick is asking TAMU. Keep cookie capture and QR/`mobile_verify` as-is and do not expand them. Prefer institution OAuth developer keys; keep PAT as advanced fallback. Unresolved authorization remains a Gate 0C blocker. If TAMU does not authorize QR, disable it server-side.
- **Tests:** unauthorized integration access.

### 2.4 S3 incomplete

- **Evidence:** `s3.py` implements `put_object` and `delete_object`. `boto3` is imported at runtime and is not in `requirements.txt`. `resources.py` content GET returns 501 for `s3://`.
- **Impact:** enabling `STORAGE_BACKEND=s3` cannot serve PDFs; startup/put may fail if boto3 is absent.
- **Plan:** OD-09 — retain local storage for private beta only after a verified database-and-file recovery drill. Do not enable incomplete S3.

### 2.5 Lightsail missing `user-data.sh`

- **Evidence:** `scripts/aws-lightsail-up.ps1` lines 52 and 130 reference `infra/aws/user-data.sh`. Repo `infra/` contains only `postgres/pg_hba.conf`.
- **Impact:** clean-clone deploy cannot create/bootstrap the instance as scripted.
- **Plan:** restore the missing script or rewrite deploy. `last-deploy.json` stores infrastructure metadata and public origins, not JWT secrets or DB passwords; still gitignore it as environment-specific. Separate risks: secret-bearing temp deploy scripts, `.env` permissions, and `StrictHostKeyChecking=no`.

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

## 3. Newly registered findings (SEC-NEW-01…07)

Independent verification is in [`A_CURRENT_STATE_AUDIT.md`](A_CURRENT_STATE_AUDIT.md) §13. All seven were confirmed as source-level risks. SEC-NEW-01 still needs a live endpoint reproduction in AUTH-02A. SEC-NEW-04 is unverified isolation, not a demonstrated sandbox escape.

| ID | Finding | Package |
| --- | --- | --- |
| SEC-NEW-01 | Access tokens and OAuth-state JWTs can share a signing key; bearer validation does not require token purpose; OAuth state is not single-use. Conditional source-level finding, not a demonstrated production compromise. Reproduce only in an isolated synthetic HTTP test under AUTH-02A. | WP-P0-AUTH-02A, WP-P0-OPS-02 |
| SEC-NEW-02 | Canvas base URL allows HTTP; no institution allowlist; redirects, pagination Link URLs, and `download_bytes` can send credentials to unvalidated destinations | WP-P0-SEC-01 |
| SEC-NEW-03 | Rate-limit identity uses unauthenticated headers; Redis errors fail open; no endpoint-specific auth/AI limits | WP-P0-SEC-02 |
| SEC-NEW-04 | Cursor agent isolation is prompt-and-cwd only; filesystem, tools, network, env, tenant, duration, and cost are not demonstrated | WP-P0-AI-01 |
| SEC-NEW-05 | Browser and server shared bearer fallbacks, including `NEXT_PUBLIC_*` tokens | WP-P0-SEC-02, OD-04 |
| SEC-NEW-06 | Web image installs with `--frozen-lockfile=false` and without copying `pnpm-lock.yaml` | WP-P0-CI-01, WP-P0-OPS-01 |
| SEC-NEW-07 | Deploy ignores health-check failure then prints `DEPLOY_OK`; SSH host verification disabled; secret-bearing temp scripts | WP-P0-OPS-01 |

## 4. Additional findings

| Risk | Evidence | Plan |
| --- | --- | --- |
| Custom integration crypto | `secret_crypto.py` HMAC stream cipher, comment “solo/dev”; key falls back to JWT secret or `dev-integrations-secret` | Standard AEAD; dedicated `INTEGRATIONS_SECRET`; dual-read migrate |
| Rate limit fail-open and spoofable identity | `rate_limit.py` uses raw Authorization/`X-User-Id` and returns True on Redis errors | See SEC-NEW-03; WP-P0-SEC-02 |
| CSP `unsafe-inline` | `next.config.mjs` | Nonce-based CSP when feasible |
| Production JWT default in Compose | `AUTH_JWT_SECRET:-change-me` | Prod profile already rejects weak secrets **if** `APP_ENV`/`APP_RUNTIME_PROFILE` is prod |
| Dead-letter replay | any authenticated owner | acceptable for single-user jobs; add admin later |
| Prompt injection | Ask concatenates chunk text; Cursor agent | delimit untrusted sources; tool allowlist already partly prompted |
| iOS remote WebView | `capacitor.config.ts` | treat host XSS as full compromise; pin origin |
| Local disk durability | `STORAGE_BACKEND=local`, `./data` mount | backups + restore drill |
| Split public origins | sslip.io vs CloudFront vs mystudyflow.app docs | selected origin `mystudyflow.app` after TAMU unblock and validation; until then keep sslip.io and the TestFlight origin guard |
| Secret regeneration | Lightsail script always `New-AppSecret` | reuse existing remote `.env` |
| No password reset / email verify | auth routes | required before broader beta |
| Register/login error copy | login reveals whether email exists | consider generic errors later |

## 5. Remediation order

See [`H_IMPLEMENTATION_TRACKER.md`](H_IMPLEMENTATION_TRACKER.md) sequence 0–13. Summary:

0. Immediate containment assessment of live exposure.
1. CI signal.
2. Session recovery.
3. Account-claim lockdown and token-purpose validation.
4. Private infrastructure, origin, reproducible deploy.
5. Secret lifecycle and key separation with credential migration.
6. Local storage durability and restore drill.
7. Canvas authorization, AEAD, outbound request validation.
8. Rate limiting, abuse prevention, browser/native boundaries.
9. AI isolation and cost controls.
10. Secure sessions, refresh, revocation.
11. Independent foundation and release-readiness verification.

## 6. Production readiness checklist (Phase 0)

- [ ] CI `api_tests` and e2e execute
- [ ] Bearer e2e for login and expired token
- [ ] `/auth/me` session recovery
- [ ] Stable JWT and integrations secrets across deploy
- [ ] Passwordless claim disabled in production
- [ ] Postgres/Redis not publicly reachable
- [ ] Lightsail/bootstrap files present
- [ ] Backup restore drill recorded
- [ ] Resource read path works for the chosen storage backend
- [ ] Canvas auth policy accepted by owner (authorization currently UNKNOWN; TAMU inquiry pending; no expansion)
- [ ] User-facing auth errors are non-raw
- [ ] Privacy review started (no compliance claims)

## 7. Security test requirements (spec §89)

Cross-user resources/calendar/paths; invalid/expired/revoked tokens; refresh misuse; password recovery; account claiming; unauthorized integrations; prompt injection; upload validation; path traversal (local FS already has a containment check); rate limiting; secret leakage; native bridge authorization; later billing/AI budget bypass; data export; account deletion.

Run these in production-mode authentication, not only `AUTH_MODE=dev`.
