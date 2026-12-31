# WP-P0-SEC-01 Stage 1 plan

**Status:** Stage 2 implementation in this PR, stacked on `WP-P0-STO-01`.  
**Depends:** `WP-P0-AUTH-02A`, `WP-P0-OPS-02`  
**Requirements:** SF-CAN-001, SF-SEC-003  
**Owner decisions:** OD-07 / OD-08 — keep Canvas cookie capture and QR/`mobile_verify` as-is; do not expand them. TAMU authorization remains unknown and is a Gate 0C blocker.

AUTH-02A may still be in flight. This package implements outbound validation and AEAD against current `main` plus the OPS/STO stack.

## 1. Scope

- HTTPS Canvas URLs in production.
- Institution/host allowlist: `canvas.tamu.edu` and `*.instructure.com`, plus optional `CANVAS_ALLOWED_HOSTS`.
- Do not forward Canvas credentials to off-allowlist redirect, pagination, or download URLs.
- Replace the custom HMAC stream cipher with AES-GCM. Dual-read legacy ciphertext.
- Leave cookie and QR login paths unchanged.

## 2. File allowlist

- `docs/spec/wp/WP-P0-SEC-01_*.md`
- `apps/api/requirements.txt`
- `apps/api/app/core/config.py`
- `apps/api/app/services/canvas_client.py`
- `apps/api/app/services/secret_crypto.py`
- `apps/api/tests/test_canvas_outbound.py`
- `apps/api/tests/test_ops_secrets.py` (legacy decrypt still required)
- `apps/api/tests/test_canvas_and_study_flows.py` only if an assertion must accept AES-GCM tokens
- `env.example`
- `docker-compose.yml` (`CANVAS_ALLOWED_HOSTS` only)

## 3. Tests

| ID | Case | Expected |
| --- | --- | --- |
| T-CAN-010 | production HTTP Canvas URL | rejected |
| T-CAN-011 | host outside allowlist | rejected |
| T-CAN-012 | pagination/download off-origin | rejected; credentials not sent |
| T-SEC-030 | AES-GCM round trip | pass |
| T-SEC-031 | legacy ciphertext still decrypts | pass |
| T-CAN-013 | cookie/QR modules unchanged in this package | no expansion |

## 4. Rollback

Revert this package. Legacy decrypt remains available only while this package is present. Do not expand Canvas cookie/QR to roll back.
