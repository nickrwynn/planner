from __future__ import annotations

from pathlib import Path


def _is_compose_contract(path: Path) -> bool:
    if not path.is_file() or path.stat().st_size == 0:
        return False
    text = path.read_text(encoding="utf-8")
    return "services:" in text and "POSTGRES_PORT" in text


def _compose_path() -> Path:
    here = Path(__file__).resolve()
    candidates = [Path("/docker-compose.yml")]
    candidates.extend(parent / "docker-compose.yml" for parent in here.parents)
    for candidate in candidates:
        if _is_compose_contract(candidate):
            return candidate
    raise FileNotFoundError(
        "docker-compose.yml not found for Compose contract tests; "
        "run from a checkout or mount the Compose file into the API container"
    )


def _compose_text() -> str:
    return _compose_path().read_text(encoding="utf-8")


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
