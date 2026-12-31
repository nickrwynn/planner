from __future__ import annotations

import re
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx

from app.core.config import get_settings


class CanvasAPIError(RuntimeError):
    def __init__(self, message: str, *, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


def _allowed_canvas_hosts() -> list[str]:
    settings = get_settings()
    raw = str(getattr(settings, "canvas_allowed_hosts", "") or "canvas.tamu.edu,.instructure.com")
    return [part.strip().lower() for part in raw.split(",") if part.strip()]


def _canonical_origin(url: str) -> tuple[str, str, int]:
    parsed = urlparse(url)
    scheme = (parsed.scheme or "").lower()
    host = (parsed.hostname or "").strip().lower().rstrip(".")
    if parsed.port is not None:
        port = parsed.port
    elif scheme == "https":
        port = 443
    elif scheme == "http":
        port = 80
    else:
        port = 0
    return scheme, host, port


def _same_origin(left: str, right: str) -> bool:
    return _canonical_origin(left) == _canonical_origin(right)


def canvas_host_allowed(host: str) -> bool:
    hostname = (host or "").split(":")[0].strip().lower().rstrip(".")
    if not hostname:
        return False
    for allowed in _allowed_canvas_hosts():
        if allowed.startswith("."):
            if hostname.endswith(allowed) or hostname == allowed[1:]:
                return True
        elif hostname == allowed:
            return True
    return False


def canvas_storage_host_allowed(host: str) -> bool:
    hostname = (host or "").split(":")[0].strip().lower().rstrip(".")
    if not hostname:
        return False
    if canvas_host_allowed(hostname):
        return True
    storage_suffixes = (
        ".canvas-user-content.com",
        ".inscloudgate.net",
    )
    for suffix in storage_suffixes:
        if hostname.endswith(suffix) or hostname == suffix[1:]:
            return True
    # Canvas file downloads redirect to signed S3 URLs. Accept only standard
    # S3 endpoint hostnames, and only as a later download hop.
    return bool(
        re.fullmatch(
            r"(?:[a-z0-9][a-z0-9.-]*\.)?s3(?:[.-](?:dualstack\.)?[a-z0-9-]+)?\.amazonaws\.com",
            hostname,
        )
    )


def assert_canvas_url_allowed(url: str, *, base_url: str | None = None) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise CanvasAPIError("Canvas URL must be a valid http(s) URL")
    settings = get_settings()
    if settings.is_production_profile() and parsed.scheme != "https":
        raise CanvasAPIError("Canvas URL must use HTTPS in production")
    if not canvas_host_allowed(parsed.hostname or ""):
        raise CanvasAPIError("Canvas host is not on the allowlist")
    if base_url:
        if not _same_origin(url, base_url):
            raise CanvasAPIError("Canvas URL must stay on the connected Canvas origin")
    return url


def assert_canvas_download_url_allowed(url: str, *, allow_storage: bool = False) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise CanvasAPIError("Canvas URL must be a valid http(s) URL")
    settings = get_settings()
    if settings.is_production_profile() and parsed.scheme != "https":
        raise CanvasAPIError("Canvas URL must use HTTPS in production")
    host = parsed.hostname or ""
    if canvas_host_allowed(host):
        return url
    if allow_storage and canvas_storage_host_allowed(host):
        return url
    raise CanvasAPIError("Canvas host is not on the allowlist")


def normalize_canvas_base_url(base_url: str) -> str:
    raw = (base_url or "").strip().rstrip("/")
    if not raw:
        raise CanvasAPIError("Canvas base URL is required")
    if "://" not in raw:
        raw = f"https://{raw}"
    parsed = urlparse(raw)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise CanvasAPIError("Canvas base URL must be a valid http(s) URL")
    scheme, host, port = _canonical_origin(raw)
    if (scheme == "https" and port == 443) or (scheme == "http" and port == 80):
        normalized = f"{scheme}://{host}"
    else:
        normalized = f"{scheme}://{host}:{port}"
    assert_canvas_url_allowed(normalized)
    return normalized


def normalize_session_cookie(raw: str) -> str:
    """Accept raw cookie value or a full `canvas_session=...` / Cookie header snippet."""
    value = (raw or "").strip()
    if not value:
        raise CanvasAPIError("Canvas session cookie is required")
    # Full Cookie header with multiple pairs
    if "canvas_session=" in value and (";" in value or value.startswith("canvas_session=")):
        parts = [p.strip() for p in value.split(";") if p.strip()]
        for part in parts:
            if part.lower().startswith("canvas_session="):
                value = part.split("=", 1)[1].strip()
                break
    elif value.lower().startswith("canvas_session="):
        value = value.split("=", 1)[1].strip()
    # Strip wrapping quotes
    if (value.startswith('"') and value.endswith('"')) or (value.startswith("'") and value.endswith("'")):
        value = value[1:-1]
    if not value:
        raise CanvasAPIError("Canvas session cookie is empty")
    return value


class CanvasClient:
    def __init__(
        self,
        *,
        base_url: str,
        access_token: str | None = None,
        session_cookie: str | None = None,
        timeout: float = 30.0,
    ):
        self.base_url = normalize_canvas_base_url(base_url)
        self.access_token = (access_token or "").strip() or None
        self.session_cookie = normalize_session_cookie(session_cookie) if session_cookie else None
        self.timeout = timeout
        if not self.access_token and not self.session_cookie:
            raise CanvasAPIError("Canvas access token or session cookie is required")

    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        if self.access_token:
            headers["Authorization"] = f"Bearer {self.access_token}"
        if self.session_cookie:
            headers["Cookie"] = f"canvas_session={self.session_cookie}"
        return headers

    def _headers_for_url(self, url: str) -> dict[str, str]:
        headers = self._headers()
        if not _same_origin(url, self.base_url):
            return {k: v for k, v in headers.items() if k.lower() not in {"authorization", "cookie"}}
        return headers

    def _url(self, path: str) -> str:
        return urljoin(f"{self.base_url}/", path.lstrip("/"))

    def _request(self, client: httpx.Client, method: str, url: str, **kwargs) -> httpx.Response:
        current = url
        headers = dict(kwargs.pop("headers", self._headers()))
        assert_canvas_url_allowed(current, base_url=self.base_url)
        for hop in range(5):
            if hop:
                # Later hops may upgrade HTTP to HTTPS or move to another
                # allowlisted Canvas host. Credentials stay on the connected origin.
                assert_canvas_url_allowed(current)
                headers = self._headers_for_url(current)
            res = client.request(method, current, headers=headers, **kwargs)
            if res.status_code not in {301, 302, 303, 307, 308}:
                return res
            location = res.headers.get("Location") or res.headers.get("location")
            if not location:
                return res
            nxt = urljoin(current, location)
            assert_canvas_url_allowed(nxt)
            current = nxt
            method = "GET"
            kwargs.pop("params", None)
        raise CanvasAPIError("Canvas request exceeded redirect limit")

    def get_json(self, path: str, *, params: dict[str, Any] | None = None) -> Any:
        try:
            with httpx.Client(timeout=self.timeout, follow_redirects=False) as client:
                res = self._request(client, "GET", self._url(path), params=params)
        except CanvasAPIError:
            raise
        except httpx.HTTPError as exc:
            raise CanvasAPIError(f"Canvas request failed: {exc}") from exc
        if res.status_code >= 400:
            detail = res.text[:300] if res.text else res.reason_phrase
            raise CanvasAPIError(f"Canvas API error ({res.status_code}): {detail}", status_code=res.status_code)
        if not res.content:
            return None
        return res.json()

    def get_paginated(self, path: str, *, params: dict[str, Any] | None = None) -> list[dict]:
        items: list[dict] = []
        next_params = dict(params or {})
        next_params.setdefault("per_page", 100)
        url = self._url(path)
        try:
            with httpx.Client(timeout=self.timeout, follow_redirects=False) as client:
                while url:
                    assert_canvas_url_allowed(url, base_url=self.base_url)
                    res = self._request(
                        client,
                        "GET",
                        url,
                        params=next_params if url == self._url(path) else None,
                    )
                    if res.status_code >= 400:
                        detail = res.text[:300] if res.text else res.reason_phrase
                        raise CanvasAPIError(
                            f"Canvas API error ({res.status_code}): {detail}",
                            status_code=res.status_code,
                        )
                    payload = res.json()
                    if isinstance(payload, list):
                        items.extend([x for x in payload if isinstance(x, dict)])
                    link = res.headers.get("Link") or res.headers.get("link") or ""
                    url = _next_link(link)
                    if url:
                        assert_canvas_url_allowed(url, base_url=self.base_url)
                    next_params = None
        except httpx.HTTPError as exc:
            raise CanvasAPIError(f"Canvas request failed: {exc}") from exc
        return items

    def get_self(self) -> dict:
        data = self.get_json("/api/v1/users/self")
        if not isinstance(data, dict):
            raise CanvasAPIError("Unexpected Canvas /users/self response")
        return data

    def list_active_courses(self) -> list[dict]:
        return self.get_paginated(
            "/api/v1/courses",
            params={
                "enrollment_state": "active",
                "include[]": ["term", "syllabus_body"],
            },
        )

    def list_assignments(self, course_id: str | int) -> list[dict]:
        return self.get_paginated(
            f"/api/v1/courses/{course_id}/assignments",
            params={"include[]": ["all_dates"]},
        )

    def list_course_files(self, course_id: str | int) -> list[dict]:
        return self.get_paginated(
            f"/api/v1/courses/{course_id}/files",
            params={"sort": "updated_at", "order": "desc"},
        )

    def get_file(self, file_id: str | int) -> dict:
        data = self.get_json(f"/api/v1/files/{file_id}")
        if not isinstance(data, dict):
            raise CanvasAPIError("Unexpected Canvas file response")
        return data

    def list_modules(self, course_id: str | int) -> list[dict]:
        return self.get_paginated(
            f"/api/v1/courses/{course_id}/modules",
            params={"include[]": ["items"]},
        )

    def list_module_items(self, course_id: str | int, module_id: str | int) -> list[dict]:
        """Full item list when include[]=items on modules is truncated."""
        return self.get_paginated(
            f"/api/v1/courses/{course_id}/modules/{module_id}/items",
            params={},
        )

    def get_page(self, course_id: str | int, page_url: str) -> dict:
        data = self.get_json(f"/api/v1/courses/{course_id}/pages/{page_url}")
        if not isinstance(data, dict):
            raise CanvasAPIError("Unexpected Canvas page response")
        return data

    def download_bytes(self, url: str, *, max_bytes: int = 20 * 1024 * 1024) -> bytes:
        if not url:
            raise CanvasAPIError("Missing download URL")
        assert_canvas_download_url_allowed(url)
        try:
            with httpx.Client(timeout=60.0, follow_redirects=False) as client:
                current = url
                res = None
                completed = False
                for hop in range(5):
                    assert_canvas_download_url_allowed(current, allow_storage=hop > 0)
                    headers = self._headers_for_url(current)
                    req = client.build_request("GET", current, headers=headers)
                    res = client.send(req, stream=True)
                    if res.status_code not in {301, 302, 303, 307, 308}:
                        completed = True
                        break
                    location = res.headers.get("Location") or res.headers.get("location")
                    res.close()
                    if not location:
                        raise CanvasAPIError("Canvas download redirect missing Location")
                    nxt = urljoin(current, location)
                    assert_canvas_download_url_allowed(nxt, allow_storage=True)
                    current = nxt
                if res is None:
                    raise CanvasAPIError("Canvas download failed")
                if not completed:
                    res.close()
                    raise CanvasAPIError("Canvas download exceeded redirect limit")
                try:
                    if res.status_code >= 400:
                        detail = res.read()[:200]
                        raise CanvasAPIError(
                            f"Canvas download error ({res.status_code}): {detail!r}",
                            status_code=res.status_code,
                        )
                    chunks: list[bytes] = []
                    total = 0
                    for chunk in res.iter_bytes():
                        total += len(chunk)
                        if total > max_bytes:
                            raise CanvasAPIError("Canvas file exceeds download size limit", status_code=413)
                        chunks.append(chunk)
                    return b"".join(chunks)
                finally:
                    res.close()
        except CanvasAPIError:
            raise
        except httpx.HTTPError as exc:
            raise CanvasAPIError(f"Canvas download failed: {exc}") from exc


def _next_link(link_header: str) -> str | None:
    # RFC 5988: <url>; rel="next"
    for part in link_header.split(","):
        chunk = part.strip()
        if 'rel="next"' not in chunk and "rel=next" not in chunk:
            continue
        if chunk.startswith("<") and ">" in chunk:
            return chunk[1 : chunk.index(">")]
    return None
