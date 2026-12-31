# WP-P0-STO-01 owner runbook

Agents must not run backups or restores against the live Lightsail host.

Default storage remains local disk. Do not set `STORAGE_BACKEND=s3` in production until a later owner decision. OD-09 keeps local storage for private beta after a verified restore drill.

## Future production drill (owner only)

1. On the host, run `scripts/backup-local.sh`.
2. Copy the backup directory off the instance.
3. Restore into a disposable environment with `scripts/restore-local.sh <backup-dir>` and the matching Postgres dump.
4. Confirm `/health`, one existing resource download, and one search query.
5. Record the drill in the Stage 3 evidence template. Do not treat backup creation alone as a restore drill.
