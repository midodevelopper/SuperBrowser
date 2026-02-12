"""
Cookie Robot API Endpoints

Provides profile warming functionality:
- Manage warming sites
- Start/stop warming runs
- Track run progress
"""

from typing import Any

import structlog
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from src.db.cookie_robot_repository import (
    CookieRobotSiteRepository,
    CookieRobotRunRepository,
)
from src.services.cookie_robot import (
    get_cookie_robot,
    ProfileNotFoundError,
    RunAlreadyActiveError,
    CookieRobot,
)

router = APIRouter()
logger = structlog.get_logger(__name__)


# ============================================================================
# Schemas
# ============================================================================


class CookieRobotSiteResponse(BaseModel):
    """Cookie robot site response schema."""

    id: str
    url: str
    name: str
    category: str | None = None
    warm_duration_seconds: int
    scroll_behavior: str
    click_elements: list[str] | None = None
    actions: list[dict[str, Any]] | None = None
    enabled: bool
    is_default: bool
    created_at: int


class CookieRobotSiteCreate(BaseModel):
    """Request schema for creating a warming site."""

    url: str = Field(..., description="Site URL")
    name: str = Field(..., description="Display name")
    category: str | None = Field(None, description="Category (search, social, etc.)")
    warm_duration_seconds: int = Field(30, ge=5, le=300, description="Time to spend on site")
    scroll_behavior: str = Field("medium", description="none, light, medium, heavy")
    click_elements: list[str] | None = Field(None, description="CSS selectors to click")
    actions: list[dict[str, Any]] | None = Field(None, description="Custom actions")
    enabled: bool = Field(True, description="Whether site is active")


class CookieRobotSiteUpdate(BaseModel):
    """Request schema for updating a warming site."""

    url: str | None = None
    name: str | None = None
    category: str | None = None
    warm_duration_seconds: int | None = Field(None, ge=5, le=300)
    scroll_behavior: str | None = None
    click_elements: list[str] | None = None
    actions: list[dict[str, Any]] | None = None
    enabled: bool | None = None


class CookieRobotRunResponse(BaseModel):
    """Cookie robot run response schema."""

    id: str
    profile_id: str
    status: str
    sites_total: int
    sites_visited: int
    sites_failed: int
    cookies_collected: int
    localstorage_items: int
    started_at: int | None = None
    completed_at: int | None = None
    duration_seconds: int | None = None
    error_message: str | None = None
    log: list[dict[str, Any]] | None = None
    created_at: int


class ProxyConfigRequest(BaseModel):
    """Proxy configuration for warming runs."""

    server: str = Field(..., description="Proxy server URL (e.g., http://proxy:8080)")
    username: str | None = Field(None, description="Proxy username")
    password: str | None = Field(None, description="Proxy password")
    bypass: str | None = Field(None, description="Comma-separated domains to bypass")


class WarmProfileRequest(BaseModel):
    """Request schema for starting a warming run."""

    site_ids: list[str] | None = Field(None, description="Specific sites to visit")
    max_sites: int | None = Field(None, ge=1, le=50, description="Max sites to visit")
    headless: bool = Field(True, description="Run browser in headless mode")
    proxy: ProxyConfigRequest | None = Field(None, description="Proxy configuration")
    timeout_per_site: int = Field(30000, ge=5000, le=120000, description="Timeout per site (ms)")


class SiteListResponse(BaseModel):
    """Response for listing sites."""

    items: list[CookieRobotSiteResponse]
    total: int


class RunListResponse(BaseModel):
    """Response for listing runs."""

    items: list[CookieRobotRunResponse]
    total: int


# ============================================================================
# Site Endpoints
# ============================================================================


@router.get("/cookie-robot/sites", response_model=SiteListResponse)
async def list_warming_sites(
    enabled_only: bool = Query(False, description="Only show enabled sites"),
    category: str | None = Query(None, description="Filter by category"),
) -> SiteListResponse:
    """
    List all warming sites.

    Args:
        enabled_only: Only return enabled sites
        category: Filter by category

    Returns:
        List of warming sites
    """
    sites = await CookieRobotSiteRepository.get_all(
        enabled_only=enabled_only,
        category=category,
    )

    items = [
        CookieRobotSiteResponse(
            id=s.id,
            url=s.url,
            name=s.name,
            category=s.category,
            warm_duration_seconds=s.warm_duration_seconds,
            scroll_behavior=s.scroll_behavior,
            click_elements=s.click_elements,
            actions=s.actions,
            enabled=s.enabled,
            is_default=s.is_default,
            created_at=s.created_at,
        )
        for s in sites
    ]

    return SiteListResponse(items=items, total=len(items))


@router.post("/cookie-robot/sites", response_model=CookieRobotSiteResponse, status_code=201)
async def create_warming_site(request: CookieRobotSiteCreate) -> CookieRobotSiteResponse:
    """
    Create a new warming site.

    Args:
        request: Site creation parameters

    Returns:
        Created site
    """
    site = await CookieRobotSiteRepository.create(
        url=request.url,
        name=request.name,
        category=request.category,
        warm_duration_seconds=request.warm_duration_seconds,
        scroll_behavior=request.scroll_behavior,
        click_elements=request.click_elements,
        actions=request.actions,
        enabled=request.enabled,
    )

    logger.info(
        "warming_site_created",
        site_id=site.id,
        url=site.url,
    )

    return CookieRobotSiteResponse(
        id=site.id,
        url=site.url,
        name=site.name,
        category=site.category,
        warm_duration_seconds=site.warm_duration_seconds,
        scroll_behavior=site.scroll_behavior,
        click_elements=site.click_elements,
        actions=site.actions,
        enabled=site.enabled,
        is_default=site.is_default,
        created_at=site.created_at,
    )


@router.get("/cookie-robot/sites/{site_id}", response_model=CookieRobotSiteResponse)
async def get_warming_site(site_id: str) -> CookieRobotSiteResponse:
    """Get a warming site by ID."""
    site = await CookieRobotSiteRepository.get_by_id(site_id)

    if not site:
        raise HTTPException(
            status_code=404,
            detail={"code": "SITE_NOT_FOUND", "message": f"Site {site_id} not found"},
        )

    return CookieRobotSiteResponse(
        id=site.id,
        url=site.url,
        name=site.name,
        category=site.category,
        warm_duration_seconds=site.warm_duration_seconds,
        scroll_behavior=site.scroll_behavior,
        click_elements=site.click_elements,
        actions=site.actions,
        enabled=site.enabled,
        is_default=site.is_default,
        created_at=site.created_at,
    )


@router.put("/cookie-robot/sites/{site_id}", response_model=CookieRobotSiteResponse)
async def update_warming_site(
    site_id: str,
    request: CookieRobotSiteUpdate,
) -> CookieRobotSiteResponse:
    """Update a warming site."""
    existing = await CookieRobotSiteRepository.get_by_id(site_id)
    if not existing:
        raise HTTPException(
            status_code=404,
            detail={"code": "SITE_NOT_FOUND", "message": f"Site {site_id} not found"},
        )

    site = await CookieRobotSiteRepository.update(
        site_id=site_id,
        url=request.url,
        name=request.name,
        category=request.category,
        warm_duration_seconds=request.warm_duration_seconds,
        scroll_behavior=request.scroll_behavior,
        click_elements=request.click_elements,
        actions=request.actions,
        enabled=request.enabled,
    )

    if not site:
        raise HTTPException(
            status_code=404,
            detail={"code": "SITE_NOT_FOUND", "message": f"Site {site_id} not found"},
        )

    logger.info("warming_site_updated", site_id=site_id)

    return CookieRobotSiteResponse(
        id=site.id,
        url=site.url,
        name=site.name,
        category=site.category,
        warm_duration_seconds=site.warm_duration_seconds,
        scroll_behavior=site.scroll_behavior,
        click_elements=site.click_elements,
        actions=site.actions,
        enabled=site.enabled,
        is_default=site.is_default,
        created_at=site.created_at,
    )


@router.delete("/cookie-robot/sites/{site_id}", status_code=204)
async def delete_warming_site(site_id: str) -> None:
    """Delete a warming site."""
    deleted = await CookieRobotSiteRepository.delete(site_id)

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail={"code": "SITE_NOT_FOUND", "message": f"Site {site_id} not found"},
        )

    logger.info("warming_site_deleted", site_id=site_id)


# ============================================================================
# Run Endpoints
# ============================================================================


@router.post("/cookie-robot/warm/{profile_id}", response_model=CookieRobotRunResponse, status_code=202)
async def start_warming_run(
    profile_id: str,
    request: WarmProfileRequest | None = None,
) -> CookieRobotRunResponse:
    """
    Start a profile warming run.

    The run executes in the background. Use GET /runs/{run_id} to track progress.

    Args:
        profile_id: Profile to warm
        request: Optional configuration

    Returns:
        Run record with initial status
    """
    if request is None:
        request = WarmProfileRequest()

    try:
        robot = get_cookie_robot()

        # Convert proxy config if provided
        proxy_config = None
        if request.proxy:
            proxy_config = {
                "server": request.proxy.server,
                "username": request.proxy.username,
                "password": request.proxy.password,
                "bypass": request.proxy.bypass,
            }

        run = await robot.warm_profile(
            profile_id=profile_id,
            site_ids=request.site_ids,
            max_sites=request.max_sites,
            headless=request.headless,
            proxy_config=proxy_config,
            timeout_per_site=request.timeout_per_site,
        )

        logger.info(
            "warming_run_started",
            run_id=run.id,
            profile_id=profile_id,
        )

        return CookieRobotRunResponse(
            id=run.id,
            profile_id=run.profile_id,
            status=run.status,
            sites_total=run.sites_total,
            sites_visited=run.sites_visited,
            sites_failed=run.sites_failed,
            cookies_collected=run.cookies_collected,
            localstorage_items=run.localstorage_items,
            started_at=run.started_at,
            completed_at=run.completed_at,
            duration_seconds=run.duration_seconds,
            error_message=run.error_message,
            log=run.log,
            created_at=run.created_at,
        )

    except ProfileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )
    except RunAlreadyActiveError as e:
        raise HTTPException(
            status_code=409,
            detail={"code": "RUN_ALREADY_ACTIVE", "message": str(e)},
        )


@router.get("/cookie-robot/runs/{run_id}", response_model=CookieRobotRunResponse)
async def get_run_status(run_id: str) -> CookieRobotRunResponse:
    """
    Get warming run status.

    Args:
        run_id: Run ID

    Returns:
        Run details with progress
    """
    run = await CookieRobotRunRepository.get_by_id(run_id)

    if not run:
        raise HTTPException(
            status_code=404,
            detail={"code": "RUN_NOT_FOUND", "message": f"Run {run_id} not found"},
        )

    return CookieRobotRunResponse(
        id=run.id,
        profile_id=run.profile_id,
        status=run.status,
        sites_total=run.sites_total,
        sites_visited=run.sites_visited,
        sites_failed=run.sites_failed,
        cookies_collected=run.cookies_collected,
        localstorage_items=run.localstorage_items,
        started_at=run.started_at,
        completed_at=run.completed_at,
        duration_seconds=run.duration_seconds,
        error_message=run.error_message,
        log=run.log,
        created_at=run.created_at,
    )


@router.get("/cookie-robot/runs", response_model=RunListResponse)
async def list_runs(
    profile_id: str = Query(..., description="Profile ID to get runs for"),
    limit: int = Query(10, ge=1, le=100),
) -> RunListResponse:
    """
    List warming runs for a profile.

    Args:
        profile_id: Profile ID
        limit: Maximum runs to return

    Returns:
        List of runs (most recent first)
    """
    runs = await CookieRobotRunRepository.get_by_profile(
        profile_id=profile_id,
        limit=limit,
    )

    items = [
        CookieRobotRunResponse(
            id=r.id,
            profile_id=r.profile_id,
            status=r.status,
            sites_total=r.sites_total,
            sites_visited=r.sites_visited,
            sites_failed=r.sites_failed,
            cookies_collected=r.cookies_collected,
            localstorage_items=r.localstorage_items,
            started_at=r.started_at,
            completed_at=r.completed_at,
            duration_seconds=r.duration_seconds,
            error_message=r.error_message,
            log=r.log,
            created_at=r.created_at,
        )
        for r in runs
    ]

    return RunListResponse(items=items, total=len(items))


@router.post("/cookie-robot/runs/{run_id}/cancel", status_code=200)
async def cancel_run(run_id: str) -> dict[str, str]:
    """
    Cancel a running warming job.

    Args:
        run_id: Run ID to cancel

    Returns:
        Success message
    """
    robot = get_cookie_robot()
    cancelled = await robot.cancel_run(run_id)

    if not cancelled:
        # Check if run exists but is not active
        run = await CookieRobotRunRepository.get_by_id(run_id)
        if not run:
            raise HTTPException(
                status_code=404,
                detail={"code": "RUN_NOT_FOUND", "message": f"Run {run_id} not found"},
            )
        else:
            raise HTTPException(
                status_code=400,
                detail={"code": "RUN_NOT_ACTIVE", "message": "Run is not currently active"},
            )

    logger.info("warming_run_cancelled", run_id=run_id)

    return {"message": "Run cancelled successfully"}


# ============================================================================
# Proxy Endpoints
# ============================================================================


class VerifyProxyResponse(BaseModel):
    """Response for proxy verification."""

    success: bool
    ip: str | None = None
    latency_ms: int | None = None
    proxy_server: str
    error: str | None = None


@router.post("/cookie-robot/verify-proxy", response_model=VerifyProxyResponse)
async def verify_proxy(proxy: ProxyConfigRequest) -> VerifyProxyResponse:
    """
    Verify proxy connectivity before starting a warming run.

    Tests the proxy by connecting to an IP detection service.

    Args:
        proxy: Proxy configuration to test

    Returns:
        Verification result with detected IP and latency
    """
    result = await CookieRobot.verify_proxy({
        "server": proxy.server,
        "username": proxy.username,
        "password": proxy.password,
    })

    return VerifyProxyResponse(
        success=result.get("success", False),
        ip=result.get("ip"),
        latency_ms=result.get("latency_ms"),
        proxy_server=result.get("proxy_server", proxy.server),
        error=result.get("error"),
    )


# Also add PATCH support for site updates
@router.patch("/cookie-robot/sites/{site_id}", response_model=CookieRobotSiteResponse)
async def patch_warming_site(
    site_id: str,
    request: CookieRobotSiteUpdate,
) -> CookieRobotSiteResponse:
    """Update a warming site (partial update)."""
    existing = await CookieRobotSiteRepository.get_by_id(site_id)
    if not existing:
        raise HTTPException(
            status_code=404,
            detail={"code": "SITE_NOT_FOUND", "message": f"Site {site_id} not found"},
        )

    site = await CookieRobotSiteRepository.update(
        site_id=site_id,
        url=request.url,
        name=request.name,
        category=request.category,
        warm_duration_seconds=request.warm_duration_seconds,
        scroll_behavior=request.scroll_behavior,
        click_elements=request.click_elements,
        actions=request.actions,
        enabled=request.enabled,
    )

    if not site:
        raise HTTPException(
            status_code=404,
            detail={"code": "SITE_NOT_FOUND", "message": f"Site {site_id} not found"},
        )

    return CookieRobotSiteResponse(
        id=site.id,
        url=site.url,
        name=site.name,
        category=site.category,
        warm_duration_seconds=site.warm_duration_seconds,
        scroll_behavior=site.scroll_behavior,
        click_elements=site.click_elements,
        actions=site.actions,
        enabled=site.enabled,
        is_default=site.is_default,
        created_at=site.created_at,
    )
