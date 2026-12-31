# WP-P1-LP-01 owner runbook

This package does not deploy production.

## After merge (owner)

1. Run Alembic upgrade through `0027` on any environment you choose to update.
2. Confirm existing courses still open and that `/paths` can create “Learn Piano”.
3. Canvas cookie/QR remain unchanged.

## Rollback

If no nonacademic paths must be kept, downgrade `0027`. Otherwise leave `learning_paths` in place and revert application code.
