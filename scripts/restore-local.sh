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

compose_db_host() {
  local url
  url="$(libpq_url "${DATABASE_URL:-}")"
  [[ "$url" == *"@postgres:"* || "$url" == *"@postgres/"* || "$url" == *"@postgres" ]]
}

compose_cmd() {
  compose=(docker compose --env-file "$ROOT/.env")
  if [ ! -f "$ROOT/.env" ]; then
    compose=(docker compose --env-file "$ROOT/env.example")
  fi
  if [ -f "$ROOT/docker-compose.prod.yml" ] && [ "${APP_RUNTIME_PROFILE:-}" = "prod" ]; then
    compose+=(-f "$ROOT/docker-compose.yml" -f "$ROOT/docker-compose.prod.yml")
  else
    compose+=(-f "$ROOT/docker-compose.yml")
  fi
}

reset_schema_sql() {
  local user="${POSTGRES_USER:-planner}"
  printf 'DROP SCHEMA IF EXISTS public CASCADE; CREATE SCHEMA public; GRANT ALL ON SCHEMA public TO %s; GRANT ALL ON SCHEMA public TO public;' "$user"
}

replace_uploads() {
  local staging="$1"
  mkdir -p "$UPLOADS"
  find "$UPLOADS" -mindepth 1 -maxdepth 1 -exec rm -rf {} +
  if [ -n "$(find "$staging" -mindepth 1 -maxdepth 1 2>/dev/null)" ]; then
    cp -a "$staging"/. "$UPLOADS"/
  fi
}

if [ -z "$SRC" ] || [ ! -d "$SRC" ]; then
  echo "usage: scripts/restore-local.sh <backup-dir>" >&2
  exit 1
fi
if [ ! -f "$SRC/uploads.tar.gz" ]; then
  echo "missing $SRC/uploads.tar.gz" >&2
  exit 1
fi

STAGING="$(mktemp -d)"
cleanup() {
  rm -rf "$STAGING"
}
trap cleanup EXIT
tar -C "$STAGING" -xzf "$SRC/uploads.tar.gz"

if [ "$FILES_ONLY" != "1" ]; then
  if [ ! -s "$SRC/postgres.sql" ]; then
    echo "missing $SRC/postgres.sql" >&2
    exit 1
  fi
  restored=0
  if command -v psql >/dev/null 2>&1 && [ -n "${DATABASE_URL:-}" ] && ! compose_db_host; then
    if { printf '%s\n' "$(reset_schema_sql)"; cat "$SRC/postgres.sql"; } \
      | psql -v ON_ERROR_STOP=1 --single-transaction "$(libpq_url "$DATABASE_URL")"; then
      restored=1
    fi
  fi
  if [ "$restored" -ne 1 ] && command -v docker >/dev/null 2>&1; then
    compose_cmd
    { printf '%s\n' "$(reset_schema_sql)"; cat "$SRC/postgres.sql"; } \
      | "${compose[@]}" exec -T postgres psql -v ON_ERROR_STOP=1 --single-transaction -U "${POSTGRES_USER:-planner}" "${POSTGRES_DB:-planner}"
    restored=1
  fi
  if [ "$restored" -ne 1 ]; then
    echo "database restore failed" >&2
    exit 1
  fi
fi

replace_uploads "$STAGING"
echo "RESTORE_OK $SRC"
