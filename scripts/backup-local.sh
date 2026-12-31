#!/bin/bash
# Local private-beta backup: Postgres dump (when DATABASE_URL/pg_dump available) + upload files.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
DEST="${1:-$ROOT/data/backups/$STAMP}"
UPLOADS="${STORAGE_ROOT_HOST:-$ROOT/data/uploads}"

mkdir -p "$DEST"
if [ -d "$UPLOADS" ]; then
  tar -C "$UPLOADS" -czf "$DEST/uploads.tar.gz" .
else
  tar -czf "$DEST/uploads.tar.gz" --files-from /dev/null
fi

if command -v pg_dump >/dev/null 2>&1 && [ -n "${DATABASE_URL:-}" ]; then
  pg_dump "$DATABASE_URL" > "$DEST/postgres.sql"
elif command -v docker >/dev/null 2>&1; then
  docker compose --env-file "$ROOT/env.example" exec -T postgres pg_dump -U "${POSTGRES_USER:-planner}" "${POSTGRES_DB:-planner}" > "$DEST/postgres.sql" || true
fi

printf '%s\n' "$STAMP" > "$DEST/BACKUP_ID"
echo "BACKUP_OK $DEST"
