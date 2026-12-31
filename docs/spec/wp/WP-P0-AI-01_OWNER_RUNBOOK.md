# WP-P0-AI-01 owner runbook

This package does not deploy production and does not rotate secrets.

## After merge (owner)

1. Set approved free-tier AI caps in the API environment. Until then the process uses TODO placeholders:
   - `AI_FREE_TIER_DAILY_REQUEST_CAP`
   - `AI_FREE_TIER_MONTHLY_REQUEST_CAP`
   - `AI_FREE_TIER_DAILY_TOKEN_CAP`
   - `AI_MAX_TOKENS_PER_REQUEST`
   - `AI_MAX_COST_USD_PER_REQUEST`
   - `AI_REQUEST_TIMEOUT_SECONDS`
2. Run migration `0026` on any environment you choose to update. This agent does not touch `54.174.177.206`.
3. Keep `CURSOR_API_KEY` only on the API host. Do not put it in `NEXT_PUBLIC_*`.
4. Confirm Ask still answers for the private owner account after isolation (`tools=[]`, sandbox, per-user cwd).
5. Gate 0C remains blocked on remaining P0 packages, Canvas authorization, and privacy review.

## Rollback

Downgrade Alembic to `0025` and revert the package commits. No learner data rewrite is required.
