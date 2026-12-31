# WP-P0-OPS-02 Stage 1 plan

**Status:** Stage 2 implementation in this PR, stacked on `WP-P0-OPS-01`.  
**Depends:** `WP-P0-OPS-01` preferred  
**Requirements:** SF-SEC-002, SF-OPS-001  
**Parent PR branch:** `cursor/wp-p0-ops-01-9a0d`

Production remains NO_GO. This package does not rotate live secrets.

## 1. Scope

- Keep `AUTH_JWT_SECRET` stable across deploys (already reused by OPS-01; this package adds the other keys).
- Separate access-token signing, OAuth-state authentication, and integration encryption keys.
- Dual-read existing Canvas/Google credentials encrypted with the legacy JWT-derived key.
- Production profile requires dedicated `INTEGRATIONS_SECRET` and `AUTH_OAUTH_STATE_SECRET`, each distinct from `AUTH_JWT_SECRET`.
- Pass `AUTH_JWT_TTL_HOURS` through Compose.

## 2. File allowlist

- `docs/spec/wp/WP-P0-OPS-02_STAGE1_PLAN.md`
- `docs/spec/wp/WP-P0-OPS-02_STAGE3_EVIDENCE.md`
- `docs/spec/wp/WP-P0-OPS-02_OWNER_RUNBOOK.md`
- `apps/api/app/core/config.py`
- `apps/api/app/main.py`
- `apps/api/app/services/secret_crypto.py`
- `apps/api/app/services/canvas_oauth.py`
- `apps/api/app/services/google_oauth.py`
- `apps/api/tests/test_ops_secrets.py`
- `apps/api/tests/test_startup_config.py` (add the new required prod secrets only)
- `docker-compose.yml` (pass TTL and separated secrets)
- `env.example`
- `scripts/lightsail-remote-deploy.sh`

No live deploy. No production secret rotation. AEAD replacement remains `WP-P0-SEC-01`.

## 3. Tests

| ID | Case | Expected |
| --- | --- | --- |
| T-SEC-020 | encrypt/decrypt with dedicated integrations key | round trip |
| T-SEC-021 | decrypt credential encrypted with legacy JWT key | readable |
| T-SEC-022 | OAuth state signed with dedicated key | JWT secret cannot verify it |
| T-SEC-023 | production missing/shared integrations or OAuth-state secret | startup rejected |
| T-OPS-020 | Compose and deploy persist separated secrets | env names present; redeploy reuses them |
| T-OPS-021 | Compose passes `AUTH_JWT_TTL_HOURS` | present |

## 4. Rollback

Revert this package. Existing credentials remain readable only while the legacy fallback is present. Do not rotate production keys to roll back.
