#!/bin/bash
# Local private-beta backup: Postgres dump + upload files.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
DEST="${1:-$ROOT/data/backups/$STAMP}"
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

read_env_value() {
  local key="$1"
  local file="$2"
  awk -F= -v k="$key" '$1 == k { sub(/^[^=]+=/, ""); print; exit }' "$file"
}

load_db_password() {
  if [ -z "${POSTGRES_PASSWORD:-}" ] && [ -f "$ROOT/.env" ]; then
    POSTGRES_PASSWORD="$(read_env_value POSTGRES_PASSWORD "$ROOT/.env")"
  fi
  if [ -z "${POSTGRES_PASSWORD:-}" ] && [ -n "${DATABASE_URL:-}" ]; then
    POSTGRES_PASSWORD="$(printf '%s' "$(libpq_url "$DATABASE_URL")" | sed -n 's#.*://[^:]*:\([^@]*\)@.*#\1#p')"
  fi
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

mkdir -p "$DEST"
if [ -d "$UPLOADS" ]; then
  tar -C "$UPLOADS" -czf "$DEST/uploads.tar.gz" .
else
  tar -czf "$DEST/uploads.tar.gz" --files-from /dev/null
fi

if [ "$FILES_ONLY" != "1" ]; then
  dumped=0
  if [ -n "${DATABASE_URL:-}" ] && ! compose_db_host; then
    if ! command -v pg_dump >/dev/null 2>&1; then
      echo "pg_dump is required for DATABASE_URL host backups" >&2
      exit 1
    fi
    pg_dump "$(libpq_url "$DATABASE_URL")" > "$DEST/postgres.sql"
    dumped=1
  elif command -v docker >/dev/null 2>&1; then
    load_db_password
    compose_cmd
    "${compose[@]}" exec -T -e "PGPASSWORD=${POSTGRES_PASSWORD:-planner}" postgres \
      pg_dump -U "${POSTGRES_USER:-planner}" "${POSTGRES_DB:-planner}" > "$DEST/postgres.sql"
    dumped=1
  fi
  if [ "$dumped" -ne 1 ] || [ ! -s "$DEST/postgres.sql" ]; then
    echo "database backup failed" >&2
    exit 1
  fi
fi

printf '%s\n' "$STAMP" > "$DEST/BACKUP_ID"
echo "BACKUP_OK $DEST"
