"""
Super Browser Engine - FastAPI Application Entry Point

This module initializes the FastAPI application that serves as the main engine
for Super Browser. It exposes REST API endpoints under /api/v1/ and provides
OpenAPI documentation at /docs.
"""

import asyncio
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncGenerator

import structlog
import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from src.api.routes import (
    health,
    profiles,
    sessions,
    anti_detect,
    advanced_presets,
    logs,
    bookmarks,
    extensions,
    tls_profiles,
    dns_resolvers,
    native_shim,
    os_helper,
    proxies,
    browser_logs,
    gui_logs,
    observability,
    real_fingerprints,
    cookie_robot,
    synchronizer,
)
from src.db.migration_runner import run_migrations
from src.logging.logger import setup_logging

# Configure structured logging
logger = structlog.get_logger(__name__)

# API version prefix
API_V1_PREFIX = "/api/v1"

# Development token for local authentication
# In production, this would be loaded from %ProgramData%\SuperBrowser\secret.token
DEV_TOKEN = os.environ.get("SB_DEV_TOKEN", "local-token-placeholder")

# Paths that don't require authentication
PUBLIC_PATHS = {
    "/api/v1/health",
    "/api/v1/health/detailed",
    "/api/v1/docs",
    "/api/v1/redoc",
    "/api/v1/openapi.json",
}

# Static files directory
STATIC_DIR = Path(__file__).parent.parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan manager.

    Handles startup and shutdown events:
    - Startup: Initialize database, run migrations, setup logging, cleanup stale runs
    - Shutdown: Close connections, cleanup resources
    """
    # Startup
    logger.info("super_browser_engine_starting", version="0.1.0")

    # Setup logging
    setup_logging()

    # Run database migrations
    try:
        await run_migrations()
        logger.info("database_migrations_complete")
    except Exception as e:
        logger.error("database_migration_failed", error=str(e))
        # Continue startup even if migrations fail (they may already be applied)

    # Cleanup stale run instances from previous crashes
    try:
        from src.db.run_instance_repository import RunInstanceRepository
        cleaned = await RunInstanceRepository.cleanup_stale_instances(
            stale_threshold_seconds=3600  # 1 hour
        )
        if cleaned > 0:
            logger.info("stale_runs_cleaned_on_startup", count=cleaned)
    except Exception as e:
        logger.error("stale_runs_cleanup_failed", error=str(e))

    # Cleanup stale profile locks from crashed sessions
    try:
        from src.db.profile_repository import ProfileRepository
        from src.core.lock_manager import LockManager

        profiles, _ = await ProfileRepository.get_all()  # Returns (profiles, count)
        locks_cleaned = 0
        for profile in profiles:
            if profile.user_data_dir:
                if LockManager.recover_stale_lock(profile.user_data_dir):
                    locks_cleaned += 1
        if locks_cleaned > 0:
            logger.info("stale_locks_cleaned_on_startup", count=locks_cleaned)
    except Exception as e:
        logger.error("stale_locks_cleanup_failed", error=str(e))

    yield

    # Shutdown
    logger.info("super_browser_engine_stopping")


def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.

    Returns:
        Configured FastAPI application instance
    """
    app = FastAPI(
        title="Super Browser Engine API",
        description=(
            "Local engine API for Super Browser. "
            "Authentication uses a local API key header X-Local-Token. "
            "All endpoints are versioned under /api/v1."
        ),
        version="0.1.0",
        docs_url=f"{API_V1_PREFIX}/docs",
        redoc_url=f"{API_V1_PREFIX}/redoc",
        openapi_url=f"{API_V1_PREFIX}/openapi.json",
        lifespan=lifespan,
    )

    # Configure CORS for local development
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Local only - restrict in production
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Global exception handler to ensure CORS headers are always present on errors
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        """
        Handle all unhandled exceptions and ensure CORS headers are included.
        This prevents CORS errors when the server returns 500 errors.
        """
        logger.error(
            "unhandled_exception",
            path=request.url.path,
            method=request.method,
            error=str(exc),
            error_type=type(exc).__name__,
        )
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": str(exc),
                }
            },
            headers={
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Methods": "*",
                "Access-Control-Allow-Headers": "*",
            },
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException):
        """
        Handle HTTP exceptions and ensure CORS headers are included.
        """
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": "HTTP_ERROR",
                    "message": exc.detail,
                }
            },
            headers={
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Methods": "*",
                "Access-Control-Allow-Headers": "*",
            },
        )

    # Token authentication middleware
    @app.middleware("http")
    async def local_token_middleware(request: Request, call_next):
        """
        Validate X-Local-Token header for protected endpoints.

        Public paths (health, docs) are excluded from authentication.
        """
        # Allow CORS preflight requests without authentication
        if request.method == "OPTIONS":
            return await call_next(request)

        # Check if path is public
        path = request.url.path
        if path in PUBLIC_PATHS or path.startswith("/api/v1/docs") or path.startswith("/api/v1/redoc") or path.startswith("/static"):
            return await call_next(request)

        # Validate token for protected endpoints
        token = request.headers.get("x-local-token")
        if not token:
            logger.warning("auth_missing", path=path)
            return JSONResponse(
                status_code=401,
                content={
                    "error": {
                        "code": "AUTH_MISSING",
                        "message": "Missing X-Local-Token header",
                    }
                },
            )

        if token != DEV_TOKEN:
            logger.warning("auth_invalid", path=path)
            return JSONResponse(
                status_code=401,
                content={
                    "error": {
                        "code": "AUTH_INVALID",
                        "message": "Invalid token",
                    }
                },
            )

        return await call_next(request)

    # API metrics middleware
    @app.middleware("http")
    async def api_metrics_middleware(request: Request, call_next):
        """
        Record API request metrics for observability.
        """
        import time
        from src.db.observability_repository import APIMetricsRepository

        start_time = time.time()
        response = await call_next(request)
        duration_ms = (time.time() - start_time) * 1000

        # Skip static files and non-API paths
        path = request.url.path
        if path.startswith("/api/v1/") and not path.startswith("/api/v1/observability"):
            # Extract endpoint pattern (remove IDs)
            import re
            endpoint = re.sub(
                r'/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}',
                '/{id}',
                path.replace("/api/v1", "")
            )

            try:
                await APIMetricsRepository.record_request(
                    endpoint=endpoint,
                    method=request.method,
                    status_code=response.status_code,
                    latency_ms=duration_ms,
                )
            except Exception:
                pass  # Don't fail requests due to metrics recording

        return response

    # API request logging middleware (detailed logs to api_request_logs table)
    @app.middleware("http")
    async def api_request_logging_middleware(request: Request, call_next):
        """
        Record detailed API request logs to api_request_logs table.
        """
        import time
        from src.db.api_request_repository import APIRequestRepository

        start_time = time.time()
        request_id = request.headers.get("X-Request-ID")
        correlation_id = request.headers.get("X-Correlation-ID")
        profile_id = request.headers.get("X-Profile-ID")

        # Get request size if available
        content_length = request.headers.get("content-length")
        request_size = int(content_length) if content_length else None

        status_code = 500
        response_size = None
        error_message = None

        try:
            response = await call_next(request)
            status_code = response.status_code
            # Get response size if available
            response_length = response.headers.get("content-length")
            response_size = int(response_length) if response_length else None
            return response
        except Exception as e:
            error_message = str(e)
            raise
        finally:
            duration_ms = int((time.time() - start_time) * 1000)

            # Skip static files, health checks, and log upload endpoints to reduce noise
            path = request.url.path
            skip_paths = ["/static", "/api/v1/health", "/api/v1/gui-logs", "/api/v1/observability"]
            should_log = path.startswith("/api/v1/") and not any(path.startswith(p) for p in skip_paths)

            if should_log:
                try:
                    # Extract endpoint pattern (remove UUIDs)
                    import re
                    endpoint = re.sub(
                        r'/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}',
                        '/{id}',
                        path.replace("/api/v1", "")
                    )

                    await APIRequestRepository.record(
                        method=request.method,
                        endpoint=endpoint,
                        status_code=status_code,
                        duration_ms=duration_ms,
                        request_id=request_id,
                        correlation_id=correlation_id,
                        profile_id=profile_id,
                        request_size=request_size,
                        response_size=response_size,
                        error_message=error_message,
                    )
                except Exception:
                    pass  # Don't fail requests due to logging errors

    # Register API routes
    app.include_router(health.router, prefix=API_V1_PREFIX, tags=["Health"])
    app.include_router(profiles.router, prefix=API_V1_PREFIX, tags=["Profiles"])
    app.include_router(sessions.router, prefix=API_V1_PREFIX, tags=["Sessions"])
    app.include_router(bookmarks.router, prefix=API_V1_PREFIX, tags=["Bookmarks"])
    app.include_router(extensions.router, prefix=API_V1_PREFIX, tags=["Extensions"])
    app.include_router(anti_detect.router, prefix=API_V1_PREFIX, tags=["Anti-Detection"])
    app.include_router(advanced_presets.router, prefix=API_V1_PREFIX, tags=["Advanced Presets"])
    app.include_router(logs.router, prefix=API_V1_PREFIX, tags=["Logs"])
    app.include_router(tls_profiles.router, prefix=API_V1_PREFIX, tags=["TLS Profiles"])
    app.include_router(dns_resolvers.router, prefix=API_V1_PREFIX, tags=["DNS Resolvers"])
    app.include_router(native_shim.router, prefix=API_V1_PREFIX, tags=["Native Shim"])
    app.include_router(os_helper.router, prefix=API_V1_PREFIX, tags=["OS Helper"])
    app.include_router(proxies.router, prefix=API_V1_PREFIX, tags=["Proxies"])
    app.include_router(browser_logs.router, prefix=API_V1_PREFIX, tags=["Browser Logs"])
    app.include_router(gui_logs.router, prefix=API_V1_PREFIX, tags=["GUI Logs"])
    app.include_router(observability.router, prefix=API_V1_PREFIX, tags=["Observability"])
    app.include_router(real_fingerprints.router, prefix=API_V1_PREFIX, tags=["Real Fingerprints"])
    app.include_router(cookie_robot.router, prefix=API_V1_PREFIX, tags=["Cookie Robot"])
    app.include_router(synchronizer.router, prefix=API_V1_PREFIX, tags=["Synchronizer"])

    # Mount static files for test harness pages
    if STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
        logger.info("static_files_mounted", directory=str(STATIC_DIR))

    return app


# Create the application instance
app = create_app()


def run_server(
    host: str = "127.0.0.1",
    port: int = 8000,
    reload: bool = False,
) -> None:
    """
    Run the FastAPI server using uvicorn.

    Args:
        host: Host address to bind to (default: 127.0.0.1 for local only)
        port: Port number to listen on (default: 8000)
        reload: Enable auto-reload for development (default: False)
    """
    uvicorn.run(
        "src.api.main:app",
        host=host,
        port=port,
        reload=reload,
        log_level="info",
    )


if __name__ == "__main__":
    run_server(reload=True)