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


def test_origin_check_ignores_default_https_port_and_trailing_dot():
    assert normalize_canvas_base_url("https://canvas.tamu.edu.:443") == "https://canvas.tamu.edu"
    assert assert_canvas_url_allowed(
        "https://canvas.tamu.edu/api/v1/courses?page=2",
        base_url="https://canvas.tamu.edu",
    )


def _patch_httpx(monkeypatch, handler):
    transport = httpx.MockTransport(handler)

    class PatchedClient(httpx.Client):
        def __init__(self, *args, **kwargs):
            kwargs["transport"] = transport
            super().__init__(*args, **kwargs)

    monkeypatch.setattr("app.services.canvas_client.httpx.Client", PatchedClient)


def test_download_follows_canvas_storage_redirect_without_credentials(monkeypatch):
    seen: list[tuple[str, str | None]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((str(request.url), request.headers.get("authorization")))
        if request.url.host == "canvas.tamu.edu":
            return httpx.Response(
                302,
                headers={"Location": "https://inst-fs.inscloudgate.net/files/notes.pdf"},
            )
        return httpx.Response(200, content=b"pdf-bytes")

    _patch_httpx(monkeypatch, handler)
    client = CanvasClient(base_url="https://canvas.tamu.edu", access_token="tok")
    assert client.download_bytes("https://canvas.tamu.edu/files/1/download") == b"pdf-bytes"
    assert seen[0][1] == "Bearer tok"
    assert seen[1][0].startswith("https://inst-fs.inscloudgate.net/")
    assert seen[1][1] is None


def test_download_strips_credentials_for_other_allowlisted_host(monkeypatch):
    seen: list[str | None] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.headers.get("authorization"))
        return httpx.Response(200, content=b"other-tenant")

    _patch_httpx(monkeypatch, handler)
    client = CanvasClient(base_url="https://canvas.tamu.edu", access_token="tok")
    assert client.download_bytes("https://school.instructure.com/files/1/download") == b"other-tenant"
    assert seen == [None]


def test_api_redirect_allows_https_upgrade_and_strips_credentials(monkeypatch):
    seen: list[tuple[str, str | None]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((str(request.url), request.headers.get("authorization")))
        if request.url.scheme == "http":
            return httpx.Response(302, headers={"Location": "https://canvas.tamu.edu/api/v1/users/self"})
        return httpx.Response(200, json={"id": 1})

    _patch_httpx(monkeypatch, handler)
    client = CanvasClient(base_url="http://canvas.tamu.edu", access_token="tok")
    assert client.get_json("/api/v1/users/self") == {"id": 1}
    assert seen[0][1] == "Bearer tok"
    assert seen[1][0].startswith("https://canvas.tamu.edu/")
    assert seen[1][1] is None


def test_download_rejects_non_s3_amazonaws_redirect(monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "canvas.tamu.edu":
            return httpx.Response(302, headers={"Location": "https://evil.example.amazonaws.com/secret"})
        return httpx.Response(200, content=b"nope")

    _patch_httpx(monkeypatch, handler)
    client = CanvasClient(base_url="https://canvas.tamu.edu", access_token="tok")
    with pytest.raises(CanvasAPIError, match="allowlist"):
        client.download_bytes("https://canvas.tamu.edu/files/1/download")


def test_download_follows_standard_s3_redirect_without_credentials(monkeypatch):
    seen: list[tuple[str, str | None]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((str(request.url), request.headers.get("authorization")))
        if request.url.host == "canvas.tamu.edu":
            return httpx.Response(
                302,
                headers={"Location": "https://inst-fs.s3.us-east-1.amazonaws.com/files/notes.pdf"},
            )
        return httpx.Response(200, content=b"s3-bytes")

    _patch_httpx(monkeypatch, handler)
    client = CanvasClient(base_url="https://canvas.tamu.edu", access_token="tok")
    assert client.download_bytes("https://canvas.tamu.edu/files/1/download") == b"s3-bytes"
    assert seen[1][1] is None


def test_download_redirect_limit_raises_canvas_error(monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(302, headers={"Location": "https://canvas.tamu.edu/files/next"})

    _patch_httpx(monkeypatch, handler)
    client = CanvasClient(base_url="https://canvas.tamu.edu", access_token="tok")
    with pytest.raises(CanvasAPIError, match="redirect limit"):
        client.download_bytes("https://canvas.tamu.edu/files/1/download")
