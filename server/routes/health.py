"""Health check endpoints."""

from fastapi import APIRouter, Request

router = APIRouter()


@router.get("/health")
async def health_check(request: Request):
    """
    Basic health check.

    Returns server status and version.
    """
    return {
        "status": "ok",
        "version": "1.0.0",
        "service": "super-browser-sync",
    }


@router.get("/ready")
async def readiness_check(request: Request):
    """
    Readiness check - verifies database connectivity.
    """
    try:
        # Ping MongoDB
        await request.app.state.db.command("ping")
        return {"status": "ready", "database": "connected"}
    except Exception as e:
        return {"status": "not_ready", "database": "disconnected", "error": str(e)}


@router.get("/live")
async def liveness_check():
    """
    Liveness check - simple check that server is running.
    """
    return {"status": "alive"}
