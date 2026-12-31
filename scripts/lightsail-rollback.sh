#!/bin/bash
# Roll back StudyFlows to the previously recorded git SHA.
# Keeps the existing /opt/studyflows/.env secrets. Does not rotate credentials.
set -euo pipefail

APP_DIR=/opt/studyflows
ENV_FILE="$APP_DIR/.env"
PREV_SHA_FILE="$APP_DIR/.previous-sha"
COMPOSE=(sudo docker compose --env-file "$ENV_FILE" -f docker-compose.yml -f docker-compose.prod.yml)

health_ok() {
  local body
  body="$(curl -fsS http://127.0.0.1:3000/backend/health)"
  printf '%s' "$body" | grep -Eq '"status"[[:space:]]*:[[:space:]]*"ok"'
}

if [ ! -f "$ENV_FILE" ]; then
  echo "missing $ENV_FILE; rollback requires the existing secrets" >&2
  exit 1
fi
if [ ! -f "$PREV_SHA_FILE" ]; then
  echo "missing $PREV_SHA_FILE; cannot determine previous SHA" >&2
  exit 1
fi

PREV_SHA="$(tr -d '[:space:]' < "$PREV_SHA_FILE")"
if [ -z "$PREV_SHA" ]; then
  echo "previous SHA is empty" >&2
  exit 1
fi

cd "$APP_DIR"
CURRENT_SHA="$(git rev-parse HEAD)"
echo "$CURRENT_SHA" > "$PREV_SHA_FILE"
git fetch origin "$PREV_SHA" || git fetch --unshallow || true
git checkout "$PREV_SHA"
git reset --hard "$PREV_SHA"

chmod 600 "$ENV_FILE"
"${COMPOSE[@]}" up --build -d postgres redis api worker web
"${COMPOSE[@]}" exec -T api alembic -c alembic.ini upgrade head

ready=0
for _ in $(seq 1 30); do
  if health_ok; then
    ready=1
    break
  fi
  sleep 2
done

if [ "$ready" -ne 1 ]; then
  echo "Health check failed; rollback aborted" >&2
  exit 1
fi

echo "ROLLBACK_OK ${PREV_SHA}"
