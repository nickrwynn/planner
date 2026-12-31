# WP-P0-SEC-02 Stage 3 evidence

**Package:** WP-P0-SEC-02 — Rate limiting, abuse prevention, browser/native security  
**Branch:** `cursor/wp-p0-sec-02-9a0d`  
**Production:** NO_GO

## Tests run

```text
python3 -m pytest -q
188 passed
```

New/updated coverage:
- spoofed `X-User-Id` cannot mint a separate rate-limit bucket
- Redis errors fail closed on `/auth/login`
- forwarded client IP uses the proxy-appended hop, not a caller-prepended value
- audience-bearing session tokens keep per-user buckets
- expire failures do not deny under-limit requests
- production overlay keeps the API unpublished and binds web to localhost
- bearer client no longer reads shared env tokens
- Capacitor origin remains sslip.io with cleartext disabled and `allowNavigation` pinned

No unsupported privacy or compliance claims were added.

## Not executed

- Native Swift plugin runtime tests
- Live abuse testing against production
- AUTH-01 session recovery (other track)

## Release recommendation

Merge after CI-01 is green. AUTH-01 remains required for Gate 0C session recovery.
