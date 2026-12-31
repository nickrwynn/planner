# WP-P0-OPS-02 Stage 3 evidence

**Package:** WP-P0-OPS-02 — Stable secrets, separated keys, credential migration  
**Branch:** `cursor/wp-p0-ops-02-9a0d`  
**Stacked on:** `cursor/wp-p0-ops-01-9a0d`  
**Live secret rotation:** not executed  
**Production:** NO_GO

## Tests run

```text
python3 -m pytest -q
161 passed
```

OPS-01 evidence recorded 154 passing tests. This package adds 7 tests in `tests/test_ops_secrets.py`. Existing startup tests now supply the new required production secrets. No tests were skipped or deleted.

## Acceptance checklist

| Gate | Result |
| --- | --- |
| Dedicated integrations key round trip | pass |
| Legacy JWT-encrypted credentials remain readable | pass |
| OAuth state is not verifiable with the JWT secret | pass |
| Production rejects missing or shared secrets | pass |
| Compose passes TTL and separated secrets | pass |
| Redeploy reuses integrations and OAuth-state secrets | pass (script inspection) |

## Not executed

- Live `.env` edits or production redeploy
- GitHub Actions on this SHA before CI-01 is on `main`

## Release recommendation

Merge after OPS-01 is on `main` and required checks pass. Owner must add the new production secrets without rotating `AUTH_JWT_SECRET`.
