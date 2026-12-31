from __future__ import annotations

import ipaddress
import time

import jwt
from fastapi import Request
from redis import Redis
from starlette.responses import JSONResponse

from app.core.config import get_settings


_AUTH_PREFIXES = ("/auth/login", "/auth/register")
_AI_PREFIXES = ("/ai",)


class RedisRateLimiter:
    """Distributed fixed-window rate limiter backed by Redis."""

    def __init__(
        self,
        *,
        redis: Redis,
        window_seconds: int,
        max_requests: int,
        auth_max_requests: int | None = None,
        ai_max_requests: int | None = None,
    ):
        self.redis = redis
        self.window_seconds = max(1, int(window_seconds))
        self.max_requests = max(1, int(max_requests))
        self.auth_max_requests = max(1, int(auth_max_requests or max(5, self.max_requests // 6)))
        self.ai_max_requests = max(1, int(ai_max_requests or max(10, self.max_requests // 4)))
        self._namespace = "rate-limit:v2"

    def _is_trusted_proxy(self, host: str) -> bool:
        try:
            addr = ipaddress.ip_address(host)
        except ValueError:
            return host in {"testclient", "localhost"}
        return bool(addr.is_private or addr.is_loopback)

    def _client_ip(self, request: Request) -> str:
        peer = request.client.host if request.client else "unknown"
        if not self._is_trusted_proxy(peer):
            return peer
        hops = [part.strip() for part in (request.headers.get("x-forwarded-for") or "").split(",") if part.strip()]
        for hop in reversed(hops):
            if not self._is_trusted_proxy(hop):
                return hop
        if hops:
            return hops[-1]
        real_ip = (request.headers.get("x-real-ip") or "").strip()
        if real_ip:
            return real_ip
        return peer

    def _validated_user_id(self, request: Request) -> str | None:
        token = request.headers.get("Authorization", "").strip()
        if not token.lower().startswith("bearer ") or len(token) <= 7:
            return None
        raw = token.split(" ", 1)[1].strip()
        settings = get_settings()
        secret = str(settings.auth_jwt_secret or "").strip()
        if not secret:
            return None
        try:
            decode_kwargs: dict = {
                "jwt": raw,
                "key": secret,
                "algorithms": [settings.auth_jwt_algorithm],
                "options": {"require": ["sub", "exp", "iat"]},
                "leeway": max(0, int(settings.auth_jwt_leeway_seconds)),
            }
            if settings.auth_jwt_issuer:
                decode_kwargs["issuer"] = settings.auth_jwt_issuer
            if settings.auth_jwt_audience:
                decode_kwargs["audience"] = settings.auth_jwt_audience
            claims = jwt.decode(**decode_kwargs)
        except Exception:
            return None
        sub = str(claims.get("sub") or "").strip()
        return sub or None

    def _identity(self, request: Request) -> str:
        # Auth endpoints ignore bearer headers so callers cannot mint buckets.
        # Other routes use a validated user id, otherwise the real client IP.
        if request.url.path.startswith(_AUTH_PREFIXES):
            return f"ip:{self._client_ip(request)}"
        user_id = self._validated_user_id(request)
        if user_id:
            return f"user:{user_id}"
        return f"ip:{self._client_ip(request)}"

    def _limit_for(self, path: str) -> int:
        if path.startswith(_AUTH_PREFIXES):
            return self.auth_max_requests
        if path.startswith(_AI_PREFIXES):
            return self.ai_max_requests
        return self.max_requests

    def _fail_closed(self, path: str) -> bool:
        return path.startswith(_AUTH_PREFIXES) or path.startswith(_AI_PREFIXES)

    def _key(self, request: Request) -> str:
        bucket = int(time.time() // self.window_seconds)
        return f"{self._namespace}:{self._identity(request)}:{request.url.path}:{bucket}"

    def allow(self, request: Request) -> bool:
        key = self._key(request)
        try:
            count = int(self.redis.incr(key))
        except Exception:
            # Auth and AI fail closed. Other routes stay available if Redis blips.
            return not self._fail_closed(request.url.path)
        try:
            ttl = int(self.redis.ttl(key))
        except Exception:
            ttl = -1
        if count == 1 or ttl < 0:
            try:
                self.redis.expire(key, self.window_seconds + 1)
            except Exception:
                # Keep the counted request decision even if TTL setup fails.
                pass
        return count <= self._limit_for(request.url.path)


def make_rate_limit_middleware(limiter: RedisRateLimiter):
    async def middleware(request: Request, call_next):
        if request.url.path == "/health":
            return await call_next(request)
        if not limiter.allow(request):
            return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded"})
        return await call_next(request)

    return middleware
