from __future__ import annotations

import hashlib
import time

from fastapi import Request
from redis import Redis
from starlette.responses import JSONResponse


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

    def _identity(self, request: Request) -> str:
        # Do not trust unauthenticated X-User-Id. Prefer a presented bearer token
        # hash, otherwise the direct client IP.
        token = request.headers.get("Authorization", "").strip()
        if token.lower().startswith("bearer ") and len(token) > 7:
            token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()[:16]
            return f"token:{token_hash}"
        host = request.client.host if request.client else "unknown"
        return f"ip:{host}"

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
            if count == 1:
                self.redis.expire(key, self.window_seconds + 1)
            return count <= self._limit_for(request.url.path)
        except Exception:
            # Auth and AI fail closed. Other routes stay available if Redis blips.
            return not self._fail_closed(request.url.path)


def make_rate_limit_middleware(limiter: RedisRateLimiter):
    async def middleware(request: Request, call_next):
        if request.url.path == "/health":
            return await call_next(request)
        if not limiter.allow(request):
            return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded"})
        return await call_next(request)

    return middleware
