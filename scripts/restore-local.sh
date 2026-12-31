#!/bin/bash
# Restore a local backup created by scripts/backup-local.sh.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="${1:-}"
UPLOADS="${STORAGE_ROOT_HOST:-$ROOT/data/uploads}"

if [ -z "$SRC" ] || [ ! -d "$SRC" ]; then
  echo "usage: scripts/restore-local.sh <backup-dir>" >&2
  exit 1
fi
if [ ! -f "$SRC/uploads.tar.gz" ]; then
  echo "missing $SRC/uploads.tar.gz" >&2
  exit 1
fi

mkdir -p "$UPLOADS"
tar -C "$UPLOADS" -xzf "$SRC/uploads.tar.gz"

if [ -f "$SRC/postgres.sql" ] && command -v psql >/dev/null 2>&1 && [ -n "${DATABASE_URL:-}" ]; then
  psql "$DATABASE_URL" < "$SRC/postgres.sql"
fi

echo "RESTORE_OK $SRC"
