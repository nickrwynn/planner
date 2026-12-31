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

db_role_from_url() {
  local url user
  url="$(libpq_url "${DATABASE_URL:-}")"
  user="$(printf '%s' "$url" | sed -n 's#^[a-zA-Z0-9+]*://\([^:/?@]*\).*#\1#p')"
  if [[ "$user" =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]]; then
    printf '%s' "$user"
    return
  fi
  printf '%s' "${POSTGRES_USER:-planner}"
}

reset_schema_sql() {
  local user="${1:-${POSTGRES_USER:-planner}}"
  if [[ ! "$user" =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]]; then
    echo "invalid database role for schema reset" >&2
    exit 1
  fi
  printf 'DROP SCHEMA IF EXISTS public CASCADE; CREATE SCHEMA public; GRANT ALL ON SCHEMA public TO %s; GRANT ALL ON SCHEMA public TO public;' "$user"
}

replace_uploads() {
  local staging="$1"
  local parent previous incoming
  parent="$(dirname "$UPLOADS")"
  mkdir -p "$parent"
  previous="${UPLOADS}.restore-prev"
  incoming="${UPLOADS}.restore-new"
  rm -rf "$previous" "$incoming"
  mkdir -p "$incoming"
  if [ -n "$(find "$staging" -mindepth 1 -maxdepth 1 2>/dev/null)" ]; then
    cp -a "$staging"/. "$incoming"/
  fi
  if [ -d "$UPLOADS" ]; then
    mv "$UPLOADS" "$previous"
  fi
  if ! mv "$incoming" "$UPLOADS"; then
    rm -rf "$UPLOADS"
    if [ -d "$previous" ]; then
      mv "$previous" "$UPLOADS"
    fi
    echo "upload restore failed" >&2
    exit 1
  fi
  rm -rf "$previous"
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
  if [ -n "${DATABASE_URL:-}" ] && ! compose_db_host; then
    if ! command -v psql >/dev/null 2>&1; then
      echo "psql is required for DATABASE_URL host restores" >&2
      exit 1
    fi
    { printf '%s\n' "$(reset_schema_sql "$(db_role_from_url)")"; cat "$SRC/postgres.sql"; } \
      | psql -v ON_ERROR_STOP=1 --single-transaction "$(libpq_url "$DATABASE_URL")"
    restored=1
  elif command -v docker >/dev/null 2>&1; then
    load_db_password
    compose_cmd
    { printf '%s\n' "$(reset_schema_sql "${POSTGRES_USER:-planner}")"; cat "$SRC/postgres.sql"; } \
      | "${compose[@]}" exec -T -e "PGPASSWORD=${POSTGRES_PASSWORD:-planner}" postgres \
        psql -v ON_ERROR_STOP=1 --single-transaction -U "${POSTGRES_USER:-planner}" "${POSTGRES_DB:-planner}"
    restored=1
  fi
  if [ "$restored" -ne 1 ]; then
    echo "database restore failed" >&2
    exit 1
  fi
fi

replace_uploads "$STAGING"
echo "RESTORE_OK $SRC"
