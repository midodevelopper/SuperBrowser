"""
Real Fingerprints API Endpoints

Provides management for imported real device fingerprints:
- CRUD operations
- Profile assignment
- Bulk import
- Statistics
"""

from typing import Any

import structlog
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from src.db.real_fingerprint_repository import RealFingerprintRepository

router = APIRouter()
logger = structlog.get_logger(__name__)


# ============================================================================
# Schemas
# ============================================================================


class RealFingerprintResponse(BaseModel):
    """Real fingerprint response schema."""

    id: str
    name: str | None = None
    platform: str
    browser: str
    browser_version: str | None = None
    os_version: str | None = None
    location_hint: str | None = None
    fingerprint_json: dict[str, Any]
    canvas_hash: str | None = None
    webgl_hash: str | None = None
    audio_hash: str | None = None
    fonts_hash: str | None = None
    is_exclusive: bool
    reserved_by_profile_id: str | None = None
    usage_count: int
    source: str | None = None
    created_at: int


class RealFingerprintSummaryResponse(BaseModel):
    """Summarized fingerprint response (without full fingerprint_json)."""

    id: str
    name: str | None = None
    platform: str
    browser: str
    browser_version: str | None = None
    os_version: str | None = None
    is_exclusive: bool
    reserved_by_profile_id: str | None = None
    usage_count: int
    source: str | None = None
    created_at: int


class RealFingerprintCreate(BaseModel):
    """Request schema for creating a real fingerprint."""

    platform: str = Field(..., description="Platform (windows, macos, linux, android, ios)")
    browser: str = Field(..., description="Browser name (chrome, firefox, safari, edge)")
    fingerprint_json: dict[str, Any] = Field(..., description="Complete fingerprint data")
    name: str | None = Field(None, description="Optional name/label")
    browser_version: str | None = Field(None, description="Browser version")
    os_version: str | None = Field(None, description="OS version")
    location_hint: str | None = Field(None, description="Geographic hint")
    canvas_hash: str | None = Field(None, description="Canvas fingerprint hash")
    webgl_hash: str | None = Field(None, description="WebGL fingerprint hash")
    audio_hash: str | None = Field(None, description="Audio fingerprint hash")
    fonts_hash: str | None = Field(None, description="Fonts fingerprint hash")
    is_exclusive: bool = Field(False, description="Whether only one profile can use it")
    source: str | None = Field(None, description="Source identifier")


class BulkImportRequest(BaseModel):
    """Request schema for bulk import."""

    fingerprints: list[dict[str, Any]] = Field(
        ...,
        description="List of fingerprint objects with at minimum: platform, browser, fingerprint_json"
    )
    source: str | None = Field(None, description="Source identifier for all imports")


class BulkImportResponse(BaseModel):
    """Response for bulk import."""

    success_count: int
    failed_count: int
    total: int


class AssignRequest(BaseModel):
    """Request schema for assigning fingerprint to profile."""

    profile_id: str = Field(..., description="Profile ID to assign to")


class RealFingerprintListResponse(BaseModel):
    """Response for listing fingerprints."""

    items: list[RealFingerprintSummaryResponse]
    total: int
    limit: int
    offset: int
    has_more: bool


class RealFingerprintStatsResponse(BaseModel):
    """Response for fingerprint statistics."""

    total: int
    available: int
    reserved: int
    exclusive: int
    by_platform: dict[str, int]
    by_browser: dict[str, int]


# ============================================================================
# Endpoints
# ============================================================================


@router.get("/real-fingerprints", response_model=RealFingerprintListResponse)
async def list_real_fingerprints(
    limit: int = Query(default=100, le=1000, ge=1),
    offset: int = Query(default=0, ge=0),
    platform: str | None = Query(None, description="Filter by platform"),
    browser: str | None = Query(None, description="Filter by browser"),
    available_only: bool = Query(False, description="Only show unreserved fingerprints"),
) -> RealFingerprintListResponse:
    """
    List all real fingerprints.

    Args:
        limit: Maximum number of fingerprints to return
        offset: Number of fingerprints to skip
        platform: Filter by platform (windows, macos, linux, android, ios)
        browser: Filter by browser (chrome, firefox, safari, edge)
        available_only: Only return fingerprints not assigned to a profile

    Returns:
        Paginated list of fingerprints (summary view without full JSON)
    """
    fingerprints, total = await RealFingerprintRepository.get_all(
        limit=limit,
        offset=offset,
        platform=platform,
        browser=browser,
        available_only=available_only,
    )

    items = [
        RealFingerprintSummaryResponse(
            id=fp.id,
            name=fp.name,
            platform=fp.platform,
            browser=fp.browser,
            browser_version=fp.browser_version,
            os_version=fp.os_version,
            is_exclusive=fp.is_exclusive,
            reserved_by_profile_id=fp.reserved_by_profile_id,
            usage_count=fp.usage_count,
            source=fp.source,
            created_at=fp.created_at,
        )
        for fp in fingerprints
    ]

    return RealFingerprintListResponse(
        items=items,
        total=total,
        limit=limit,
        offset=offset,
        has_more=(offset + len(items)) < total,
    )


@router.post("/real-fingerprints", response_model=RealFingerprintResponse, status_code=201)
async def create_real_fingerprint(request: RealFingerprintCreate) -> RealFingerprintResponse:
    """
    Create a new real fingerprint.

    Args:
        request: Fingerprint creation parameters

    Returns:
        Created fingerprint
    """
    fingerprint = await RealFingerprintRepository.create(
        platform=request.platform,
        browser=request.browser,
        fingerprint_json=request.fingerprint_json,
        name=request.name,
        browser_version=request.browser_version,
        os_version=request.os_version,
        location_hint=request.location_hint,
        canvas_hash=request.canvas_hash,
        webgl_hash=request.webgl_hash,
        audio_hash=request.audio_hash,
        fonts_hash=request.fonts_hash,
        is_exclusive=request.is_exclusive,
        source=request.source,
    )

    logger.info(
        "real_fingerprint_created_via_api",
        fingerprint_id=fingerprint.id,
        platform=fingerprint.platform,
        browser=fingerprint.browser,
    )

    return RealFingerprintResponse(
        id=fingerprint.id,
        name=fingerprint.name,
        platform=fingerprint.platform,
        browser=fingerprint.browser,
        browser_version=fingerprint.browser_version,
        os_version=fingerprint.os_version,
        location_hint=fingerprint.location_hint,
        fingerprint_json=fingerprint.fingerprint_json,
        canvas_hash=fingerprint.canvas_hash,
        webgl_hash=fingerprint.webgl_hash,
        audio_hash=fingerprint.audio_hash,
        fonts_hash=fingerprint.fonts_hash,
        is_exclusive=fingerprint.is_exclusive,
        reserved_by_profile_id=fingerprint.reserved_by_profile_id,
        usage_count=fingerprint.usage_count,
        source=fingerprint.source,
        created_at=fingerprint.created_at,
    )


@router.post("/real-fingerprints/bulk", response_model=BulkImportResponse, status_code=201)
async def bulk_import_fingerprints(request: BulkImportRequest) -> BulkImportResponse:
    """
    Bulk import real fingerprints.

    Each fingerprint object should have at minimum:
    - platform: Platform identifier
    - browser: Browser name
    - fingerprint_json: Complete fingerprint data

    Args:
        request: Bulk import parameters

    Returns:
        Import results with success/failure counts
    """
    success_count, failed_count = await RealFingerprintRepository.bulk_import(
        fingerprints=request.fingerprints,
        source=request.source,
    )

    logger.info(
        "bulk_import_via_api",
        success=success_count,
        failed=failed_count,
        source=request.source,
    )

    return BulkImportResponse(
        success_count=success_count,
        failed_count=failed_count,
        total=success_count + failed_count,
    )


@router.get("/real-fingerprints/stats", response_model=RealFingerprintStatsResponse)
async def get_fingerprint_stats() -> RealFingerprintStatsResponse:
    """
    Get statistics about real fingerprints.

    Returns:
        Statistics including counts by platform and browser
    """
    stats = await RealFingerprintRepository.get_stats()

    return RealFingerprintStatsResponse(
        total=stats.total,
        available=stats.available,
        reserved=stats.reserved,
        exclusive=stats.exclusive,
        by_platform=stats.by_platform,
        by_browser=stats.by_browser,
    )


@router.get("/real-fingerprints/{fingerprint_id}", response_model=RealFingerprintResponse)
async def get_real_fingerprint(fingerprint_id: str) -> RealFingerprintResponse:
    """
    Get a real fingerprint by ID.

    Args:
        fingerprint_id: UUID of the fingerprint

    Returns:
        Full fingerprint details including fingerprint_json
    """
    fingerprint = await RealFingerprintRepository.get_by_id(fingerprint_id)

    if not fingerprint:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "FINGERPRINT_NOT_FOUND",
                "message": f"Fingerprint {fingerprint_id} not found",
            },
        )

    return RealFingerprintResponse(
        id=fingerprint.id,
        name=fingerprint.name,
        platform=fingerprint.platform,
        browser=fingerprint.browser,
        browser_version=fingerprint.browser_version,
        os_version=fingerprint.os_version,
        location_hint=fingerprint.location_hint,
        fingerprint_json=fingerprint.fingerprint_json,
        canvas_hash=fingerprint.canvas_hash,
        webgl_hash=fingerprint.webgl_hash,
        audio_hash=fingerprint.audio_hash,
        fonts_hash=fingerprint.fonts_hash,
        is_exclusive=fingerprint.is_exclusive,
        reserved_by_profile_id=fingerprint.reserved_by_profile_id,
        usage_count=fingerprint.usage_count,
        source=fingerprint.source,
        created_at=fingerprint.created_at,
    )


@router.delete("/real-fingerprints/{fingerprint_id}", status_code=204)
async def delete_real_fingerprint(fingerprint_id: str) -> None:
    """
    Delete a real fingerprint.

    Args:
        fingerprint_id: UUID of the fingerprint to delete
    """
    deleted = await RealFingerprintRepository.delete(fingerprint_id)

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "FINGERPRINT_NOT_FOUND",
                "message": f"Fingerprint {fingerprint_id} not found",
            },
        )

    logger.info("real_fingerprint_deleted_via_api", fingerprint_id=fingerprint_id)


@router.post("/real-fingerprints/{fingerprint_id}/assign", status_code=200)
async def assign_fingerprint_to_profile(
    fingerprint_id: str,
    request: AssignRequest,
) -> dict[str, str]:
    """
    Assign a fingerprint to a profile.

    For exclusive fingerprints, this reserves them so no other profile can use them.
    Non-exclusive fingerprints can be used by multiple profiles.

    Args:
        fingerprint_id: UUID of the fingerprint
        request: Assignment parameters

    Returns:
        Success message
    """
    # Check fingerprint exists
    fingerprint = await RealFingerprintRepository.get_by_id(fingerprint_id)
    if not fingerprint:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "FINGERPRINT_NOT_FOUND",
                "message": f"Fingerprint {fingerprint_id} not found",
            },
        )

    success = await RealFingerprintRepository.assign_to_profile(
        fingerprint_id=fingerprint_id,
        profile_id=request.profile_id,
    )

    if not success:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "ALREADY_RESERVED",
                "message": "This exclusive fingerprint is already reserved by another profile",
            },
        )

    logger.info(
        "fingerprint_assigned_via_api",
        fingerprint_id=fingerprint_id,
        profile_id=request.profile_id,
    )

    return {"message": "Fingerprint assigned successfully"}


@router.delete("/real-fingerprints/{fingerprint_id}/assign", status_code=200)
async def release_fingerprint_from_profile(fingerprint_id: str) -> dict[str, str]:
    """
    Release a fingerprint from its assigned profile.

    Args:
        fingerprint_id: UUID of the fingerprint

    Returns:
        Success message
    """
    released = await RealFingerprintRepository.release_from_profile(fingerprint_id)

    if not released:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "FINGERPRINT_NOT_FOUND",
                "message": f"Fingerprint {fingerprint_id} not found",
            },
        )

    logger.info("fingerprint_released_via_api", fingerprint_id=fingerprint_id)

    return {"message": "Fingerprint released successfully"}
