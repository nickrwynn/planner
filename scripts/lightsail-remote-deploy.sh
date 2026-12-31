#!/bin/bash
# Remote StudyFlows deploy. Invoked over SSH from scripts/aws-lightsail-up.ps1.
# Required env (exported by the operator script, never written into this file):
#   REPO_URL REPO_REF PUBLIC_ORIGIN
# Optional first-init secrets (ignored when /opt/studyflows/.env already exists):
#   INIT_PG_PASSWORD INIT_JWT_SECRET INIT_CURSOR_API_KEY
set -euo pipefail

APP_DIR=/opt/studyflows
ENV_FILE="$APP_DIR/.env"
PREV_SHA_FILE="$APP_DIR/.previous-sha"
LAST_GOOD_FILE="$APP_DIR/.last-good-sha"
ASSET_DIR=/opt/studyflows-deploy
COMPOSE=(sudo docker compose --env-file "$ENV_FILE" -f docker-compose.yml -f docker-compose.prod.yml)

require_var() {
  local name="$1"
  if [ -z "${!name:-}" ]; then
    echo "missing required deploy variable: $name" >&2
    exit 1
  fi
}

read_env_value() {
  local key="$1"
  local file="$2"
  awk -F= -v k="$key" '$1 == k { sub(/^[^=]+=/, ""); print; exit }' "$file"
}

health_ok() {
  local body
  body="$(curl -fsS http://127.0.0.1:3000/backend/health)"
  printf '%s' "$body" | grep -Eq '"status"[[:space:]]*:[[:space:]]*"ok"'
}

save_deploy_assets() {
  sudo mkdir -p "$ASSET_DIR"
  sudo cp "$APP_DIR/docker-compose.prod.yml" "$ASSET_DIR/docker-compose.prod.yml"
  sudo cp "$APP_DIR/infra/postgres/pg_hba.prod.conf" "$ASSET_DIR/pg_hba.prod.conf"
  sudo cp "$APP_DIR/scripts/lightsail-rollback.sh" "$ASSET_DIR/lightsail-rollback.sh"
}

require_var REPO_URL
require_var REPO_REF
require_var PUBLIC_ORIGIN

if [[ "$PUBLIC_ORIGIN" != https://* ]]; then
  echo "PUBLIC_ORIGIN must be HTTPS" >&2
  exit 1
fi
if [[ "$PUBLIC_ORIGIN" == *mystudyflow.app* ]]; then
  echo "PUBLIC_ORIGIN mystudyflow.app is not validated yet; keep the sslip.io origin" >&2
  exit 1
fi

sudo mkdir -p "$APP_DIR"
sudo chown ubuntu:ubuntu "$APP_DIR"

START_SHA=""
if [ -d "$APP_DIR/.git" ]; then
  START_SHA="$(git -C "$APP_DIR" rev-parse HEAD)"
fi

if [ ! -d "$APP_DIR/.git" ]; then
  # Older bootstraps wrote a marker into the clone target. Remove it so clone can proceed.
  sudo rm -f "$APP_DIR/.bootstrap-docker-ready"
  if [ -n "$(find "$APP_DIR" -mindepth 1 -maxdepth 1 2>/dev/null)" ]; then
    tmpclone="$(mktemp -d)"
    git clone --branch "$REPO_REF" "$REPO_URL" "$tmpclone/repo"
    shopt -s dotglob
    mv "$tmpclone/repo"/* "$APP_DIR"/
    rm -rf "$tmpclone"
  else
    git clone --branch "$REPO_REF" "$REPO_URL" "$APP_DIR"
  fi
else
  cd "$APP_DIR"
  git fetch origin "$REPO_REF"
  git checkout "$REPO_REF"
  git reset --hard "origin/$REPO_REF"
fi

cd "$APP_DIR"
save_deploy_assets

PG_PASSWORD=""
JWT_SECRET=""
CURSOR_KEY="${INIT_CURSOR_API_KEY:-}"
INTEGRATIONS_SECRET=""
OAUTH_STATE_SECRET=""
JWT_TTL=""

if [ -f "$ENV_FILE" ]; then
  PG_PASSWORD="$(read_env_value POSTGRES_PASSWORD "$ENV_FILE")"
  JWT_SECRET="$(read_env_value AUTH_JWT_SECRET "$ENV_FILE")"
  INTEGRATIONS_SECRET="$(read_env_value INTEGRATIONS_SECRET "$ENV_FILE")"
  OAUTH_STATE_SECRET="$(read_env_value AUTH_OAUTH_STATE_SECRET "$ENV_FILE")"
  JWT_TTL="$(read_env_value AUTH_JWT_TTL_HOURS "$ENV_FILE")"
  if [ -z "$CURSOR_KEY" ]; then
    CURSOR_KEY="$(read_env_value CURSOR_API_KEY "$ENV_FILE")"
  fi
  echo "Reusing existing remote secrets from $ENV_FILE"
else
  require_var INIT_PG_PASSWORD
  require_var INIT_JWT_SECRET
  PG_PASSWORD="$INIT_PG_PASSWORD"
  JWT_SECRET="$INIT_JWT_SECRET"
  INTEGRATIONS_SECRET="${INIT_INTEGRATIONS_SECRET:-}"
  OAUTH_STATE_SECRET="${INIT_OAUTH_STATE_SECRET:-}"
  echo "Initializing remote .env with newly generated secrets"
fi

if [ -z "$INTEGRATIONS_SECRET" ]; then
  INTEGRATIONS_SECRET="$(openssl rand -hex 24)"
fi
if [ -z "$OAUTH_STATE_SECRET" ]; then
  OAUTH_STATE_SECRET="$(openssl rand -hex 24)"
fi
if [ -z "$JWT_TTL" ]; then
  JWT_TTL=720
fi

if [ -z "$PG_PASSWORD" ] || [ -z "$JWT_SECRET" ]; then
  echo "POSTGRES_PASSWORD and AUTH_JWT_SECRET must be present for deploy" >&2
  exit 1
fi

umask 077
cat > "$ENV_FILE" <<EOF
POSTGRES_DB=planner
POSTGRES_USER=planner
POSTGRES_PASSWORD=${PG_PASSWORD}
POSTGRES_PORT=5432
REDIS_PORT=6379
API_PORT=8000
WEB_PORT=3000
APP_RUNTIME_PROFILE=prod
APP_ENV=production
DATABASE_URL=postgresql+psycopg://planner:${PG_PASSWORD}@postgres:5432/planner
REDIS_URL=redis://redis:6379/0
PUBLIC_APP_ORIGIN=${PUBLIC_ORIGIN}
CORS_ORIGINS=${PUBLIC_ORIGIN}
STORAGE_ROOT=/data/uploads
STORAGE_BACKEND=local
AUTH_MODE=bearer
AUTH_JWT_SECRET=${JWT_SECRET}
AUTH_JWT_ALGORITHM=HS256
AUTH_JWT_TTL_HOURS=${JWT_TTL}
INTEGRATIONS_SECRET=${INTEGRATIONS_SECRET}
AUTH_OAUTH_STATE_SECRET=${OAUTH_STATE_SECRET}
API_AUTH_MODE=bearer
NEXT_PUBLIC_API_AUTH_MODE=bearer
NEXT_PUBLIC_API_BASE_URL=/backend
API_INTERNAL_BASE_URL=http://api:8000
TELEMETRY_ENABLED=true
RATE_LIMIT_ENABLED=true
CANVAS_DEFAULT_BASE_URL=https://canvas.tamu.edu
CANVAS_OAUTH_REDIRECT_URI=${PUBLIC_ORIGIN}/backend/integrations/canvas/oauth/callback
CANVAS_OAUTH_SUCCESS_URL=${PUBLIC_ORIGIN}/?canvas=connected
CANVAS_OAUTH_FAILURE_URL=${PUBLIC_ORIGIN}/?canvas=error
GOOGLE_OAUTH_REDIRECT_URI=${PUBLIC_ORIGIN}/backend/integrations/google/oauth/callback
GOOGLE_OAUTH_SUCCESS_URL=${PUBLIC_ORIGIN}/oauth/done
GOOGLE_OAUTH_FAILURE_URL=${PUBLIC_ORIGIN}/oauth/done
CURSOR_MODEL=auto
CURSOR_API_KEY=${CURSOR_KEY}
EOF
chmod 600 "$ENV_FILE"

# Recreate anonymous volumes so a rebuilt image's baked /backend rewrite is served.
"${COMPOSE[@]}" up --build -d --force-recreate --renew-anon-volumes postgres redis api worker web
"${COMPOSE[@]}" exec -T api alembic -c alembic.ini upgrade head

PUBLIC_HOST="${PUBLIC_ORIGIN#https://}"
sudo docker rm -f studyflows-edge >/dev/null 2>&1 || true
sudo docker run -d --name studyflows-edge --restart unless-stopped --network host \
  -v studyflows_caddy_data:/data \
  -v studyflows_caddy_config:/config \
  caddy:2 caddy reverse-proxy --from "$PUBLIC_HOST" --to 127.0.0.1:3000

ready=0
for _ in $(seq 1 30); do
  if health_ok; then
    ready=1
    break
  fi
  sleep 2
done

if [ "$ready" -ne 1 ]; then
  echo "Health check failed; deploy aborted" >&2
  exit 1
fi

NEW_SHA="$(git rev-parse HEAD)"
CURRENT_GOOD=""
if [ -f "$LAST_GOOD_FILE" ]; then
  CURRENT_GOOD="$(tr -d '[:space:]' < "$LAST_GOOD_FILE")"
fi
if [ -n "$CURRENT_GOOD" ] && [ "$CURRENT_GOOD" != "$NEW_SHA" ]; then
  printf '%s\n' "$CURRENT_GOOD" > "$PREV_SHA_FILE"
elif [ -z "$CURRENT_GOOD" ] && [ -n "$START_SHA" ] && [ "$START_SHA" != "$NEW_SHA" ]; then
  printf '%s\n' "$START_SHA" > "$PREV_SHA_FILE"
fi
printf '%s\n' "$NEW_SHA" > "$LAST_GOOD_FILE"

echo "DEPLOY_OK ${PUBLIC_ORIGIN}"
