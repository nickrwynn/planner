from __future__ import annotations

from pathlib import Path

COMPOSE_PATH = Path(__file__).resolve().parents[3] / "docker-compose.yml"


def _compose_text() -> str:
    return COMPOSE_PATH.read_text(encoding="utf-8")


def test_compose_publishes_postgres_on_loopback_only():
    text = _compose_text()
    assert '"127.0.0.1:${POSTGRES_PORT}:5432"' in text
    assert '"${POSTGRES_PORT}:5432"' not in text.replace('"127.0.0.1:${POSTGRES_PORT}:5432"', "")


def test_compose_publishes_redis_on_loopback_only():
    text = _compose_text()
    assert '"127.0.0.1:${REDIS_PORT}:6379"' in text
    assert '"${REDIS_PORT}:6379"' not in text.replace('"127.0.0.1:${REDIS_PORT}:6379"', "")


def test_compose_passes_auth_jwt_ttl_hours():
    text = _compose_text()
    assert "AUTH_JWT_TTL_HOURS: ${AUTH_JWT_TTL_HOURS:-720}" in text
