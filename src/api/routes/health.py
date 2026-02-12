"""
Health Check Endpoints

Provides health check endpoints for monitoring the Super Browser Engine status.
"""

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from src.db.repository import get_db_status

router = APIRouter()


class HealthResponse(BaseModel):
    """Health check response schema."""

    status: str
    version: str
    timestamp: int
    database: str
    native_shim: str
    os_helper: str


class ComponentStatus(BaseModel):
    """Individual component status."""

    name: str
    status: str
    details: dict[str, Any] | None = None


class DetailedHealthResponse(BaseModel):
    """Detailed health check response with component status."""

    status: str
    version: str
    timestamp: int
    components: list[ComponentStatus]


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """
    Basic health check endpoint.

    Returns the overall health status of the Super Browser Engine,
    including database connectivity and native helper availability.

    Returns:
        HealthResponse: Current health status
    """
    # Check database status
    db_status = await get_db_status()

    # TODO: Check NativeShim status when implemented
    native_shim_status = "not_installed"  # Stubbed for M0

    # TODO: Check OSHelper status when implemented
    os_helper_status = "not_installed"  # Stubbed for M0

    # Determine overall status
    overall_status = "healthy" if db_status == "connected" else "degraded"

    return HealthResponse(
        status=overall_status,
        version="0.1.0",
        timestamp=int(datetime.now(timezone.utc).timestamp()),
        database=db_status,
        native_shim=native_shim_status,
        os_helper=os_helper_status,
    )


@router.get("/health/detailed", response_model=DetailedHealthResponse)
async def detailed_health_check() -> DetailedHealthResponse:
    """
    Detailed health check with component-level status.

    Returns status information for each component of the system,
    useful for debugging and monitoring.

    Returns:
        DetailedHealthResponse: Detailed health status per component
    """
    components = []

    # Database check
    db_status = await get_db_status()
    components.append(
        ComponentStatus(
            name="database",
            status="healthy" if db_status == "connected" else "unhealthy",
            details={"connection": db_status},
        )
    )

    # NativeShim check (stubbed)
    components.append(
        ComponentStatus(
            name="native_shim",
            status="not_available",
            details={"message": "NativeShim not implemented in M0"},
        )
    )

    # OSHelper check (stubbed)
    components.append(
        ComponentStatus(
            name="os_helper",
            status="not_available",
            details={"message": "OSHelper not implemented in M0"},
        )
    )

    # Playwright check
    try:
        from playwright.async_api import async_playwright

        components.append(
            ComponentStatus(
                name="playwright",
                status="available",
                details={"message": "Playwright library loaded"},
            )
        )
    except ImportError:
        components.append(
            ComponentStatus(
                name="playwright",
                status="not_installed",
                details={"message": "Playwright not installed. Run: sb --install-playwright"},
            )
        )

    # Determine overall status
    unhealthy_count = sum(1 for c in components if c.status == "unhealthy")
    overall_status = "healthy" if unhealthy_count == 0 else "degraded"

    return DetailedHealthResponse(
        status=overall_status,
        version="0.1.0",
        timestamp=int(datetime.now(timezone.utc).timestamp()),
        components=components,
    )
