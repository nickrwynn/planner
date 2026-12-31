from __future__ import annotations

from pathlib import Path


def _repo_root() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "apps" / "web" / "lib" / "api.ts").is_file():
            return parent
    raise AssertionError("repository root not found")


def test_bearer_client_does_not_use_shared_env_tokens():
    api_ts = (_repo_root() / "apps" / "web" / "lib" / "api.ts").read_text(encoding="utf-8")
    assert "NEXT_PUBLIC_API_BEARER_TOKEN" not in api_ts
    assert "NEXT_PUBLIC_DEV_BEARER_TOKEN" not in api_ts
    assert "API_BEARER_TOKEN" not in api_ts
    assert "DEV_BEARER_TOKEN" not in api_ts
    assert "getStoredAccessToken" in api_ts
    auth_ts = (_repo_root() / "apps" / "web" / "lib" / "auth.ts").read_text(encoding="utf-8")
    assert "aos_access_token" in auth_ts
    assert 'localStorage.getItem("aos_access_token")' not in api_ts


def test_capacitor_pins_sslip_origin_and_disables_cleartext():
    cfg = (_repo_root() / "apps" / "web" / "capacitor.config.ts").read_text(encoding="utf-8")
    assert "https://54.174.177.206.sslip.io" in cfg
    assert "cleartext: false" in cfg
    assert "allowNavigation" in cfg
    assert "54.174.177.206.sslip.io" in cfg
    workflow = (_repo_root() / ".github" / "workflows" / "ios-testflight.yml").read_text(encoding="utf-8")
    assert "mystudyflow.app" in workflow
