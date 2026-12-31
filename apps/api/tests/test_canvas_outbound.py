from __future__ import annotations

import httpx
import pytest

from app.core.config import get_settings
from app.services.canvas_client import (
    CanvasAPIError,
    CanvasClient,
    assert_canvas_url_allowed,
    normalize_canvas_base_url,
)
from app.services.secret_crypto import decrypt_secret, encrypt_secret


def test_normalize_rejects_off_allowlist_host():
    with pytest.raises(CanvasAPIError, match="allowlist"):
        normalize_canvas_base_url("https://evil.example")


def test_production_rejects_http_canvas_url(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("APP_RUNTIME_PROFILE", "prod")
    get_settings.cache_clear()
    with pytest.raises(CanvasAPIError, match="HTTPS"):
        normalize_canvas_base_url("http://canvas.tamu.edu")
    get_settings.cache_clear()


def test_download_rejects_off_origin_url():
    client = CanvasClient(base_url="https://canvas.tamu.edu", access_token="tok")
    with pytest.raises(CanvasAPIError, match="allowlist"):
        client.download_bytes("https://evil.example/file.pdf")


def test_pagination_rejects_off_origin_next_link(monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json=[{"id": 1}],
            headers={"Link": '<https://evil.example/api/v1/courses?page=2>; rel="next"'},
        )

    transport = httpx.MockTransport(handler)

    class PatchedClient(httpx.Client):
        def __init__(self, *args, **kwargs):
            kwargs["transport"] = transport
            super().__init__(*args, **kwargs)

    monkeypatch.setattr("app.services.canvas_client.httpx.Client", PatchedClient)
    client = CanvasClient(base_url="https://canvas.tamu.edu", access_token="tok")
    with pytest.raises(CanvasAPIError, match="allowlist"):
        client.list_active_courses()


def test_aesgcm_round_trip(monkeypatch):
    monkeypatch.setenv("INTEGRATIONS_SECRET", "integrations-secret-bbbbbbbbbbbbbbbb")
    get_settings.cache_clear()
    token = encrypt_secret("canvas-pat")
    assert token.startswith("v2:")
    assert decrypt_secret(token) == "canvas-pat"
    get_settings.cache_clear()


def test_assert_allows_tamu_https():
    assert assert_canvas_url_allowed("https://canvas.tamu.edu/api/v1/users/self")
