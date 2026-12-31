# WP-P0-AUTH-01 owner runbook

This package does not deploy, rotate secrets, or change the live server.

After a later owner-approved deploy of the AUTH-01 candidate:

1. Open the TestFlight or browser app with a previously stored session.
2. Confirm a valid session still reaches the dashboard.
3. Confirm an expired or invalid stored token shows sign-in recovery copy, not `Invalid bearer token`.
4. Confirm a temporary network failure keeps the stored session and offers retry.
5. Confirm a Canvas authorization failure does not sign the StudyFlows user out.

Do not rotate `AUTH_JWT_SECRET` as part of this check. Secret stability is `WP-P0-OPS-02`.
