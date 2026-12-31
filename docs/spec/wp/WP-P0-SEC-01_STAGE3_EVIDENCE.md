# WP-P0-SEC-01 Stage 3 evidence

**Package:** WP-P0-SEC-01 — Canvas authorization, credential security, outbound validation  
**Branch:** `cursor/wp-p0-sec-01-9a0d`  
**Canvas cookie/QR:** unchanged and unexpanded  
**Production:** NO_GO  
**Gate 0C:** still blocked on TAMU authorization for cookie/QR

## Tests run

```text
python3 -m pytest -q
180 passed
```

New coverage in `tests/test_canvas_outbound.py`:
- off-allowlist host rejected
- production HTTP Canvas URL rejected
- off-origin download rejected
- off-origin pagination `Link` rejected
- Canvas file redirects to Instructure storage hosts succeed without credentials
- credentials are not sent to another allowlisted Canvas host
- download redirect limit raises `CanvasAPIError`
- AES-GCM round trip

Legacy JWT-encrypted credentials still decrypt (`tests/test_ops_secrets.py`).

## Not executed

- Live Canvas calls
- TAMU authorization decision
- QR disablement (only if TAMU refuses authorization)

## Release recommendation

Do not expand cookie or QR methods. Gate 0C remains blocked until TAMU answers.
