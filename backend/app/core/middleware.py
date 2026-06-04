"""Custom middleware: request logging, rate limiting, and security headers."""

import time
import uuid
from collections import defaultdict

from fastapi import Request, Response, status
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
import logging

from app.config import settings

logger = logging.getLogger("codeintelis")


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Add correlation IDs and log every request/response."""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        correlation_id = str(uuid.uuid4())
        request.state.correlation_id = correlation_id

        from app.core.trace import set_trace_context
        set_trace_context(trace_id=correlation_id)

        start = time.perf_counter()
        logger.info(
            "request_start",
            extra={
                "correlation_id": correlation_id,
                "method": request.method,
                "path": request.url.path,
                "client": request.client.host if request.client else "unknown",
            },
        )

        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - start) * 1000

        response.headers["X-Correlation-ID"] = correlation_id
        logger.info(
            "request_end",
            extra={
                "correlation_id": correlation_id,
                "status": response.status_code,
                "elapsed_ms": f"{elapsed_ms:.1f}",
            },
        )
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Sliding-window rate limiter (in-memory, per-IP) with path-specific overrides.

    Auth endpoints get stricter limits to prevent brute-force and credential stuffing.
    For production, replace with Redis-backed implementation.
    """

    AUTH_PATH_LIMITS: dict[str, tuple[int, int]] = {
        "/api/auth/login": (10, 60),
        "/api/auth/register": (5, 60),
        "/api/auth/refresh": (20, 60),
    }

    def __init__(self, app, max_requests: int = 0, window_seconds: int = 0):
        super().__init__(app)
        self.max_requests = max_requests or settings.RATE_LIMIT_REQUESTS
        self.window_seconds = window_seconds or settings.RATE_LIMIT_WINDOW_SECONDS
        self._hits: dict[str, list[float]] = defaultdict(list)

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        if request.url.path == "/api/health":
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        path = request.url.path
        now = time.time()

        max_req, window_sec = self.AUTH_PATH_LIMITS.get(
            path, (self.max_requests, self.window_seconds)
        )

        bucket_key = f"{client_ip}:{path}" if path in self.AUTH_PATH_LIMITS else client_ip
        window_start = now - window_sec

        self._hits[bucket_key] = [
            t for t in self._hits[bucket_key] if t > window_start
        ]

        if len(self._hits[bucket_key]) >= max_req:
            return Response(
                content='{"detail":"Rate limit exceeded. Try again later."}',
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                media_type="application/json",
            )

        self._hits[bucket_key].append(now)
        return await call_next(request)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add security headers to every response."""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        if not settings.DEBUG:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response
