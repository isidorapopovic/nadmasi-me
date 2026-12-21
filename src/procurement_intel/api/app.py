"""FastAPI application factory with security headers and safe CORS."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from procurement_intel.api.commercial_routes import commercial_router
from procurement_intel.api.intelligence_routes import intelligence_router
from procurement_intel.api.rate_limit import SlidingWindowRateLimiter
from procurement_intel.api.routes import router
from procurement_intel.api.security import parse_cors_origins
from procurement_intel.db import DatabaseSessionManager


def create_app(
    *,
    db_manager: DatabaseSessionManager,
    cors_origins: list[str] | None = None,
    enable_docs: bool = True,
    rate_limiter: SlidingWindowRateLimiter | None = None,
) -> FastAPI:
    """Create a configured read-only FastAPI app with zero live scraping."""
    app = FastAPI(
        title="Serbian Public Procurement Intelligence API",
        version="0.9.0",
        docs_url="/docs" if enable_docs else None,
        redoc_url="/redoc" if enable_docs else None,
        openapi_url="/openapi.json" if enable_docs else None,
    )
    app.state.db_manager = db_manager
    limiter = rate_limiter or SlidingWindowRateLimiter()
    app.state.rate_limiter = limiter

    origins = cors_origins if cors_origins is not None else parse_cors_origins()
    if origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=origins,
            allow_credentials=False,
            allow_methods=["GET", "POST"],
            allow_headers=["Authorization", "Content-Type"],
        )

    @app.middleware("http")
    async def security_and_rate_limit_middleware(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        allowed, limit, remaining, retry_after = limiter.check(request)
        if not allowed:
            resp = JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Retry later."},
            )
            resp.headers["Retry-After"] = str(retry_after)
            resp.headers["X-RateLimit-Limit"] = str(limit)
            resp.headers["X-RateLimit-Remaining"] = "0"
            resp.headers["X-Content-Type-Options"] = "nosniff"
            resp.headers["X-Frame-Options"] = "DENY"
            resp.headers["Referrer-Policy"] = "no-referrer"
            return resp

        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-RateLimit-Limit"] = str(limit)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        if request.url.path.startswith("/api/v1/admin/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, _exc: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"},
        )

    app.include_router(router)
    app.include_router(intelligence_router)
    app.include_router(commercial_router)
    return app
