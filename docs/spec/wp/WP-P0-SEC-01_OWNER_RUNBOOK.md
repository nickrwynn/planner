# WP-P0-SEC-01 owner runbook

Agents must not change live Canvas credentials or disable cookie/QR on the production host.

## TAMU authorization (owner only)

1. Ask TAMU whether current Canvas cookie capture and QR/`mobile_verify` are authorized.
2. If authorized, record the answer. Cookie/QR may stay as-is and still must not be expanded.
3. If not authorized, disable QR server-side in a later owner-approved change. Do not delete existing account data.
4. Unresolved authorization remains a Gate 0C blocker.

## Credential re-encryption

New writes use AES-GCM (`v2:` tokens). Existing HMAC-stream tokens remain readable. No production re-encrypt job is required for this package.
