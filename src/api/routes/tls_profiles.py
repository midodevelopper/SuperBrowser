"""
TLS Profile Endpoints

Provides TLS/JA3 profile management:
- CRUD operations for TLS profiles
- TLS fingerprint testing

Implementation: M4 milestone
"""

from typing import Any

import structlog
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from src.db.tls_profile_repository import TLSProfileRepository
from src.native_client.shim_client import get_shim_client

router = APIRouter()
logger = structlog.get_logger(__name__)


# ============================================================================
# Schemas
# ============================================================================


class TLSProfileResponse(BaseModel):
    """TLS profile response schema."""

    id: str
    name: str
    ja3_config: dict[str, Any] | None = None
    description: str | None = None
    created_at: int


class TLSProfileCreate(BaseModel):
    """Request schema for creating a TLS profile."""

    name: str = Field(..., min_length=1, max_length=255, description="Profile name")
    ja3_config: dict[str, Any] | None = Field(
        None,
        description="JA3 fingerprint configuration",
        json_schema_extra={
            "example": {
                "cipher_suites": [
                    "TLS_AES_128_GCM_SHA256",
                    "TLS_AES_256_GCM_SHA384",
                    "TLS_CHACHA20_POLY1305_SHA256",
                ],
                "extensions": [
                    "server_name",
                    "supported_versions",
                    "key_share",
                ],
                "elliptic_curves": ["x25519", "secp256r1", "secp384r1"],
                "ec_point_formats": ["uncompressed"],
            }
        },
    )
    description: str | None = Field(None, max_length=1000, description="Optional description")


class TLSProfileUpdate(BaseModel):
    """Request schema for updating a TLS profile."""

    name: str | None = Field(None, min_length=1, max_length=255)
    ja3_config: dict[str, Any] | None = None
    description: str | None = None


class TLSProfileListResponse(BaseModel):
    """Response for listing TLS profiles."""

    items: list[TLSProfileResponse]
    total: int
    limit: int
    offset: int
    has_more: bool


class TLSTestRequest(BaseModel):
    """Request for TLS profile testing."""

    test_host: str = Field(
        default="ja3er.com",
        description="Host to test TLS handshake against",
    )


class TLSTestResponse(BaseModel):
    """Response for TLS profile testing."""

    profile_id: str
    test_host: str
    observed_ja3: str | None = None
    expected_ja3: str | None = None
    match: bool
    details: dict[str, Any] | None = None
    error: str | None = None


# ============================================================================
# Endpoints
# ============================================================================


@router.get("/tls-profiles", response_model=TLSProfileListResponse)
async def list_tls_profiles(
    limit: int = Query(default=100, le=1000, ge=1),
    offset: int = Query(default=0, ge=0),
) -> TLSProfileListResponse:
    """
    List all TLS profiles.

    Args:
        limit: Maximum number of profiles to return
        offset: Number of profiles to skip

    Returns:
        TLSProfileListResponse: Paginated list of TLS profiles
    """
    profiles, total = await TLSProfileRepository.get_all(
        limit=limit,
        offset=offset,
    )

    items = [
        TLSProfileResponse(
            id=p.id,
            name=p.name,
            ja3_config=p.ja3_config,
            description=p.description,
            created_at=p.created_at,
        )
        for p in profiles
    ]

    return TLSProfileListResponse(
        items=items,
        total=total,
        limit=limit,
        offset=offset,
        has_more=(offset + len(items)) < total,
    )


@router.post("/tls-profiles", response_model=TLSProfileResponse, status_code=201)
async def create_tls_profile(request: TLSProfileCreate) -> TLSProfileResponse:
    """
    Create a new TLS profile.

    Args:
        request: TLS profile creation parameters

    Returns:
        TLSProfileResponse: Created TLS profile
    """
    # Check for duplicate name
    existing = await TLSProfileRepository.get_by_name(request.name)
    if existing:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "DUPLICATE_NAME",
                "message": f"TLS profile with name '{request.name}' already exists",
            },
        )

    profile = await TLSProfileRepository.create(
        name=request.name,
        ja3_config=request.ja3_config,
        description=request.description,
    )

    logger.info(
        "tls_profile_created",
        profile_id=profile.id,
        name=profile.name,
    )

    return TLSProfileResponse(
        id=profile.id,
        name=profile.name,
        ja3_config=profile.ja3_config,
        description=profile.description,
        created_at=profile.created_at,
    )


@router.get("/tls-profiles/{profile_id}", response_model=TLSProfileResponse)
async def get_tls_profile(profile_id: str) -> TLSProfileResponse:
    """
    Get a TLS profile by ID.

    Args:
        profile_id: UUID of the TLS profile

    Returns:
        TLSProfileResponse: TLS profile details
    """
    profile = await TLSProfileRepository.get_by_id(profile_id)

    if not profile:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "TLS_PROFILE_NOT_FOUND",
                "message": f"TLS profile {profile_id} not found",
            },
        )

    return TLSProfileResponse(
        id=profile.id,
        name=profile.name,
        ja3_config=profile.ja3_config,
        description=profile.description,
        created_at=profile.created_at,
    )


@router.put("/tls-profiles/{profile_id}", response_model=TLSProfileResponse)
async def update_tls_profile(
    profile_id: str,
    request: TLSProfileUpdate,
) -> TLSProfileResponse:
    """
    Update a TLS profile.

    Args:
        profile_id: UUID of the TLS profile
        request: Update parameters

    Returns:
        TLSProfileResponse: Updated TLS profile
    """
    # Check profile exists
    existing = await TLSProfileRepository.get_by_id(profile_id)
    if not existing:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "TLS_PROFILE_NOT_FOUND",
                "message": f"TLS profile {profile_id} not found",
            },
        )

    # Check for duplicate name if name is being updated
    if request.name and request.name != existing.name:
        name_check = await TLSProfileRepository.get_by_name(request.name)
        if name_check:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "DUPLICATE_NAME",
                    "message": f"TLS profile with name '{request.name}' already exists",
                },
            )

    profile = await TLSProfileRepository.update(
        profile_id=profile_id,
        name=request.name,
        ja3_config=request.ja3_config,
        description=request.description,
    )

    if not profile:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "TLS_PROFILE_NOT_FOUND",
                "message": f"TLS profile {profile_id} not found",
            },
        )

    logger.info("tls_profile_updated", profile_id=profile_id)

    return TLSProfileResponse(
        id=profile.id,
        name=profile.name,
        ja3_config=profile.ja3_config,
        description=profile.description,
        created_at=profile.created_at,
    )


@router.delete("/tls-profiles/{profile_id}", status_code=204)
async def delete_tls_profile(profile_id: str) -> None:
    """
    Delete a TLS profile.

    Args:
        profile_id: UUID of the TLS profile to delete
    """
    deleted = await TLSProfileRepository.delete(profile_id)

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "TLS_PROFILE_NOT_FOUND",
                "message": f"TLS profile {profile_id} not found",
            },
        )

    logger.info("tls_profile_deleted", profile_id=profile_id)


@router.post("/tls-profiles/{profile_id}/test", response_model=TLSTestResponse)
async def test_tls_profile(
    profile_id: str,
    request: TLSTestRequest,
) -> TLSTestResponse:
    """
    Test a TLS profile by performing a handshake against a test host.

    This endpoint requires the NativeShim service to be running.

    Args:
        profile_id: UUID of the TLS profile to test
        request: Test parameters

    Returns:
        TLSTestResponse: Test results including observed JA3 fingerprint
    """
    # Get profile
    profile = await TLSProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "TLS_PROFILE_NOT_FOUND",
                "message": f"TLS profile {profile_id} not found",
            },
        )

    # Check NativeShim availability
    shim_client = get_shim_client()
    available = await shim_client.check_availability()

    if not available:
        return TLSTestResponse(
            profile_id=profile_id,
            test_host=request.test_host,
            match=False,
            error="NativeShim service is not running. Start the service to test TLS profiles.",
        )

    # Test via NativeShim
    try:
        result = await shim_client.test_tls_profile(
            tls_profile_id=profile_id,
            test_host=request.test_host,
        )

        return TLSTestResponse(
            profile_id=profile_id,
            test_host=request.test_host,
            observed_ja3=result.get("observed_ja3"),
            expected_ja3=result.get("expected_ja3"),
            match=result.get("match", False),
            details=result.get("details"),
        )

    except NotImplementedError:
        return TLSTestResponse(
            profile_id=profile_id,
            test_host=request.test_host,
            match=False,
            error="TLS testing not yet implemented in NativeShim",
        )
    except Exception as e:
        logger.error("tls_profile_test_failed", profile_id=profile_id, error=str(e))
        return TLSTestResponse(
            profile_id=profile_id,
            test_host=request.test_host,
            match=False,
            error=str(e),
        )
