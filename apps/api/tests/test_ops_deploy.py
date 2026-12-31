from __future__ import annotations

from pathlib import Path

import pytest


def _repo_root() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "docker-compose.yml").is_file() and (parent / "scripts").is_dir():
            return parent
    pytest.skip(
        "repository files are not mounted in the API container",
        allow_module_level=True,
    )


ROOT = _repo_root()


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def test_user_data_bootstrap_script_exists():
    path = ROOT / "infra" / "aws" / "user-data.sh"
    assert path.is_file()
    text = path.read_text(encoding="utf-8")
    assert "docker-compose-plugin" in text
    assert "/var/lib/studyflows/bootstrap-docker-ready" in text
    assert "/opt/studyflows/.bootstrap-docker-ready" not in text
    lightsail = _read("scripts/aws-lightsail-up.ps1")
    assert "infra\\aws\\user-data.sh" in lightsail or "infra/aws/user-data.sh" in lightsail


def test_prod_overlay_hides_database_and_redis_ports():
    overlay = _read("docker-compose.prod.yml")
    assert "postgres:" in overlay
    assert "redis:" in overlay
    assert "ports: !reset []" in overlay
    assert "ports: !override" in overlay
    assert overlay.count("ports:") == overlay.count("ports: !reset []") + overlay.count("ports: !override")
    assert "volumes: !reset []" in overlay
    assert "api:" in overlay
    assert "127.0.0.1:${WEB_PORT}:3000" in overlay
    hba = _read("infra/postgres/pg_hba.prod.conf")
    for line in hba.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        assert "trust" not in stripped.split()
        assert "scram-sha-256" in stripped


def test_deploy_scripts_verify_ssh_host_keys():
    for rel in (
        "scripts/aws-lightsail-up.ps1",
        "scripts/lightsail-remote-deploy.sh",
        "scripts/lightsail-rollback.sh",
    ):
        text = _read(rel)
        assert "StrictHostKeyChecking=no" not in text
        assert "UserKnownHostsFile=NUL" not in text
    lightsail = _read("scripts/aws-lightsail-up.ps1")
    assert "StrictHostKeyChecking=" in lightsail
    assert "accept-new" in lightsail
    assert "UserKnownHostsFile=" in lightsail
    assert "return @{ Code = $LASTEXITCODE;" in lightsail
    assert "Copy-UnixFile" in lightsail


def test_health_check_failure_fails_deploy():
    deploy = _read("scripts/lightsail-remote-deploy.sh")
    rollback = _read("scripts/lightsail-rollback.sh")
    lightsail = _read("scripts/aws-lightsail-up.ps1")
    assert "backend/health || true" not in deploy
    assert "curl -fsS http://127.0.0.1:3000/backend/health" in deploy
    assert "DEPLOY_OK" in deploy
    assert deploy.index("Health check failed") < deploy.index("DEPLOY_OK")
    assert "ROLLBACK_OK" in rollback
    assert "Health check failed" in rollback
    assert "curl -fsS http://127.0.0.1:3000/backend/health || true" not in lightsail


def test_current_origin_remains_sslip_and_testflight_guard_stays():
    lightsail = _read("scripts/aws-lightsail-up.ps1")
    deploy = _read("scripts/lightsail-remote-deploy.sh")
    workflow = _read(".github/workflows/ios-testflight.yml")
    capacitor = _read("apps/web/capacitor.config.ts")
    assert ".sslip.io" in lightsail
    assert "create-distribution" not in lightsail
    assert "mystudyflow.app is not validated yet" in deploy
    assert "https://54.174.177.206.sslip.io" in workflow
    assert "mystudyflow.app" in workflow
    assert "https://54.174.177.206.sslip.io" in capacitor


def test_web_image_bakes_internal_api_rewrite_and_lockfile():
    dockerfile = _read("apps/web/Dockerfile")
    compose = _read("docker-compose.yml")
    assert "COPY package.json pnpm-lock.yaml pnpm-workspace.yaml turbo.json /app/" in dockerfile
    assert "pnpm install --frozen-lockfile" in dockerfile
    assert "ARG API_INTERNAL_BASE_URL=http://api:8000" in dockerfile
    assert "API_INTERNAL_BASE_URL: ${API_INTERNAL_BASE_URL:-http://api:8000}" in compose


def test_redeploy_reuses_existing_secrets():
    deploy = _read("scripts/lightsail-remote-deploy.sh")
    assert "Reusing existing remote secrets" in deploy
    assert "read_env_value POSTGRES_PASSWORD" in deploy
    assert "read_env_value AUTH_JWT_SECRET" in deploy
    assert "read_env_value INTEGRATIONS_SECRET" in deploy
    assert "INTEGRATIONS_SECRET=${INTEGRATIONS_SECRET}" in deploy
    lightsail = _read("scripts/aws-lightsail-up.ps1")
    assert "INIT_JWT_SECRET=" in lightsail
    # Secrets travel in a restricted temp env file, not inside the deploy script body.
    assert "__JWT_SECRET__" not in lightsail


def test_rollback_keeps_existing_env_and_health_gate():
    rollback = _read("scripts/lightsail-rollback.sh")
    deploy = _read("scripts/lightsail-remote-deploy.sh")
    assert "/opt/studyflows/.env" in rollback
    assert ".previous-sha" in rollback
    assert "docker-compose.prod.yml" in rollback
    assert "Does not rotate credentials" in rollback
    assert "restore_deploy_assets" in rollback
    assert "LAST_GOOD_FILE" in deploy
    assert deploy.index("DEPLOY_OK") > deploy.index("LAST_GOOD_FILE")
    assert '[ "$CURRENT_GOOD" != "$NEW_SHA" ]' in deploy
    assert "--renew-anon-volumes" in deploy


def test_verify_release_checks_health_through_web_origin():
    makefile = _read("Makefile")
    verify = makefile.split("verify-release:", 1)[1]
    assert "docker-compose.prod.yml" in verify
    assert "http://127.0.0.1:3000/backend/health" in verify
    assert "http://localhost:8000/health" not in verify


def test_last_deploy_json_is_gitignored():
    gitignore = _read(".gitignore")
    assert "infra/aws/last-deploy.json" in gitignore


def test_decrypt_falls_back_to_jwt_secret_after_integrations_secret_changes(monkeypatch):
    from app.core.config import get_settings
    from app.services.secret_crypto import decrypt_secret, encrypt_secret

    monkeypatch.setenv("INTEGRATIONS_SECRET", "")
    monkeypatch.setenv("AUTH_JWT_SECRET", "jwt-secret-aaaaaaaaaaaaaaaaaaaaaaaa")
    get_settings.cache_clear()
    token = encrypt_secret("legacy-canvas-token")

    monkeypatch.setenv("INTEGRATIONS_SECRET", "integrations-secret-bbbbbbbbbbbbbbbb")
    get_settings.cache_clear()
    assert decrypt_secret(token) == "legacy-canvas-token"
    get_settings.cache_clear()
