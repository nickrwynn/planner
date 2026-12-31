#!/bin/bash
# Restore a local backup created by scripts/backup-local.sh.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="${1:-}"
UPLOADS="${STORAGE_ROOT_HOST:-$ROOT/data/uploads}"
FILES_ONLY="${BACKUP_FILES_ONLY:-0}"

libpq_url() {
  local url="$1"
  url="${url/postgresql+psycopg:\/\//postgresql://}"
  url="${url/postgresql+psycopg2:\/\//postgresql://}"
  printf '%s' "$url"
}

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

if [ "$FILES_ONLY" != "1" ]; then
  if [ ! -s "$SRC/postgres.sql" ]; then
    echo "missing $SRC/postgres.sql" >&2
    exit 1
  fi
  restored=0
  if command -v psql >/dev/null 2>&1 && [ -n "${DATABASE_URL:-}" ]; then
    psql -v ON_ERROR_STOP=1 --single-transaction "$(libpq_url "$DATABASE_URL")" < "$SRC/postgres.sql"
    restored=1
  elif command -v docker >/dev/null 2>&1; then
    compose=(docker compose --env-file "$ROOT/.env")
    if [ ! -f "$ROOT/.env" ]; then
      compose=(docker compose --env-file "$ROOT/env.example")
    fi
    if [ -f "$ROOT/docker-compose.prod.yml" ] && [ "${APP_RUNTIME_PROFILE:-}" = "prod" ]; then
      compose+=(-f "$ROOT/docker-compose.yml" -f "$ROOT/docker-compose.prod.yml")
    else
      compose+=(-f "$ROOT/docker-compose.yml")
    fi
    "${compose[@]}" exec -T postgres psql -v ON_ERROR_STOP=1 --single-transaction -U "${POSTGRES_USER:-planner}" "${POSTGRES_DB:-planner}" < "$SRC/postgres.sql"
    restored=1
  fi
  if [ "$restored" -ne 1 ]; then
    echo "database restore failed" >&2
    exit 1
  fi
fi

echo "RESTORE_OK $SRC"
