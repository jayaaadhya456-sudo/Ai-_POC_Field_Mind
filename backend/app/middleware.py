"""Cross-cutting HTTP concerns (docs/02 §2.8 observability + security).

`setup_app(app)` registers:
  * structured request logging with a per-request id (structlog)
  * a consistent error envelope `{ "error": { code, message, details } }` (API spec §1)
  * security response headers
  * an optional in-memory per-IP rate limiter (RATE_LIMIT_PER_MIN > 0)

These are deliberately dependency-light; in production the rate limiter moves to
the API gateway and logs ship to a managed sink — same shapes, different host.
"""
from __future__ import annotations

import logging
import time
import uuid
from collections import defaultdict, deque

import structlog
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import settings

log = structlog.get_logger()


def configure_logging() -> None:
    logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, settings.log_level.upper(), logging.INFO)
        ),
    )


class RequestLogMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        rid = uuid.uuid4().hex[:12]
        structlog.contextvars.bind_contextvars(request_id=rid)
        start = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            log.exception("request.error", method=request.method, path=request.url.path)
            structlog.contextvars.clear_contextvars()
            raise
        dur_ms = round((time.perf_counter() - start) * 1000, 1)
        if not request.url.path.startswith("/health"):
            log.info(
                "request",
                method=request.method,
                path=request.url.path,
                status=response.status_code,
                duration_ms=dur_ms,
            )
        response.headers["X-Request-ID"] = rid
        structlog.contextvars.clear_contextvars()
        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("X-XSS-Protection", "0")
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Sliding-window per-IP limiter. Disabled when RATE_LIMIT_PER_MIN == 0."""

    def __init__(self, app, limit_per_min: int) -> None:
        super().__init__(app)
        self.limit = limit_per_min
        self.hits: dict[str, deque] = defaultdict(deque)

    async def dispatch(self, request: Request, call_next):
        if self.limit <= 0 or request.url.path.startswith("/health"):
            return await call_next(request)
        ip = request.client.host if request.client else "unknown"
        now = time.time()
        window = self.hits[ip]
        while window and window[0] < now - 60:
            window.popleft()
        if len(window) >= self.limit:
            return _envelope(429, "rate_limited", "Too many requests — slow down.")
        window.append(now)
        return await call_next(request)


def _envelope(status: int, code: str, message: str, details=None) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message, "details": details}})


def setup_app(app: FastAPI) -> None:
    configure_logging()

    # Order matters: rate limit outermost, then security headers, then logging.
    app.add_middleware(RequestLogMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RateLimitMiddleware, limit_per_min=settings.rate_limit_per_min)

    @app.exception_handler(StarletteHTTPException)
    async def _http_exc(_request: Request, exc: StarletteHTTPException):
        return _envelope(exc.status_code, f"http_{exc.status_code}", str(exc.detail))

    @app.exception_handler(RequestValidationError)
    async def _validation_exc(_request: Request, exc: RequestValidationError):
        return _envelope(422, "validation_error", "Request validation failed", exc.errors())

    @app.exception_handler(Exception)
    async def _unhandled(_request: Request, exc: Exception):
        log.exception("unhandled_error", error=str(exc))
        return _envelope(500, "internal_error", "An unexpected error occurred")
