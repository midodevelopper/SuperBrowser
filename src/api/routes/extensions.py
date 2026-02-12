"""
Extension Packs Management Endpoints

Provides CRUD operations for extension packs:
- Create, read, update, delete extension packs
- Attach/detach packs to profiles
- List packs

Implementation: M2 milestone
"""

from typing import Any

import structlog
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from src.db.extension_pack_repository import ExtensionPackRepository
from src.db.profile_repository import ProfileRepository

logger = structlog.get_logger(__name__)
router = APIRouter()


# ============================================================================
# Schemas
# ============================================================================


class ExtensionConfig(BaseModel):
    """Configuration for a single extension."""

    path: str = Field(..., description="Path to extension directory or CRX file")
    enabled: bool = Field(True, description="Whether extension is enabled")
    options: dict[str, Any] | None = Field(None, description="Extension-specific options")


class ExtensionPackCreateRequest(BaseModel):
    """Request for creating an extension pack."""

    name: str = Field(..., min_length=1, max_length=255, description="Pack name (unique)")
    description: str | None = Field(None, description="Pack description")
    extensions: list[ExtensionConfig] = Field(default_factory=list, description="Extension configs")
    enabled: bool = Field(True, description="Whether pack is enabled")


class ExtensionPackUpdateRequest(BaseModel):
    """Request for updating an extension pack."""

    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None
    extensions: list[ExtensionConfig] | None = None
    enabled: bool | None = None


class ExtensionPackResponse(BaseModel):
    """Response for extension pack operations."""

    id: str
    name: str
    description: str | None = None
    extensions: list[ExtensionConfig]
    enabled: bool
    created_at: int
    updated_at: int


class PaginatedExtensionPacks(BaseModel):
    """Paginated list of extension packs."""

    items: list[ExtensionPackResponse]
    total: int
    limit: int
    offset: int
    has_more: bool


class AttachRequest(BaseModel):
    """Request for attaching a pack to a profile."""

    enabled: bool = Field(True, description="Whether pack is enabled for this profile")


# ============================================================================
# List Extension Packs
# ============================================================================


@router.get("/extension-packs", response_model=PaginatedExtensionPacks)
async def list_extension_packs(
    limit: int = Query(default=100, le=1000, ge=1),
    offset: int = Query(default=0, ge=0),
    enabled_only: bool = Query(False, description="Only return enabled packs"),
) -> PaginatedExtensionPacks:
    """
    List all extension packs.

    Args:
        limit: Maximum items to return
        offset: Number of items to skip
        enabled_only: Only return enabled packs

    Returns:
        PaginatedExtensionPacks: Paginated list of extension packs
    """
    packs, total = await ExtensionPackRepository.get_all(
        limit=limit,
        offset=offset,
        enabled_only=enabled_only,
    )

    items = [
        ExtensionPackResponse(
            id=p.id,
            name=p.name,
            description=p.description,
            extensions=[ExtensionConfig(**e) for e in p.extensions],
            enabled=p.enabled,
            created_at=p.created_at,
            updated_at=p.updated_at,
        )
        for p in packs
    ]

    return PaginatedExtensionPacks(
        items=items,
        total=total,
        limit=limit,
        offset=offset,
        has_more=offset + len(items) < total,
    )


# ============================================================================
# Create Extension Pack
# ============================================================================


@router.post("/extension-packs", response_model=ExtensionPackResponse, status_code=201)
async def create_extension_pack(request: ExtensionPackCreateRequest) -> ExtensionPackResponse:
    """
    Create a new extension pack.

    Args:
        request: Pack creation parameters

    Returns:
        ExtensionPackResponse: Created pack details
    """
    # Check if name already exists
    existing = await ExtensionPackRepository.get_by_name(request.name)
    if existing:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "PACK_EXISTS",
                "message": f"Extension pack with name '{request.name}' already exists",
            },
        )

    extensions_data = [e.model_dump() for e in request.extensions]

    pack = await ExtensionPackRepository.create(
        name=request.name,
        description=request.description,
        extensions=extensions_data,
        enabled=request.enabled,
    )

    return ExtensionPackResponse(
        id=pack.id,
        name=pack.name,
        description=pack.description,
        extensions=[ExtensionConfig(**e) for e in pack.extensions],
        enabled=pack.enabled,
        created_at=pack.created_at,
        updated_at=pack.updated_at,
    )


# ============================================================================
# Get Extension Pack
# ============================================================================


@router.get("/extension-packs/{pack_id}", response_model=ExtensionPackResponse)
async def get_extension_pack(pack_id: str) -> ExtensionPackResponse:
    """
    Get an extension pack by ID.

    Args:
        pack_id: UUID of the extension pack

    Returns:
        ExtensionPackResponse: Pack details
    """
    pack = await ExtensionPackRepository.get_by_id(pack_id)

    if not pack:
        raise HTTPException(
            status_code=404,
            detail={"code": "PACK_NOT_FOUND", "message": f"Extension pack {pack_id} not found"},
        )

    return ExtensionPackResponse(
        id=pack.id,
        name=pack.name,
        description=pack.description,
        extensions=[ExtensionConfig(**e) for e in pack.extensions],
        enabled=pack.enabled,
        created_at=pack.created_at,
        updated_at=pack.updated_at,
    )


# ============================================================================
# Update Extension Pack
# ============================================================================


@router.put("/extension-packs/{pack_id}", response_model=ExtensionPackResponse)
async def update_extension_pack(
    pack_id: str,
    request: ExtensionPackUpdateRequest,
) -> ExtensionPackResponse:
    """
    Update an extension pack.

    Args:
        pack_id: UUID of the extension pack
        request: Update parameters

    Returns:
        ExtensionPackResponse: Updated pack details
    """
    # Check if pack exists
    existing = await ExtensionPackRepository.get_by_id(pack_id)
    if not existing:
        raise HTTPException(
            status_code=404,
            detail={"code": "PACK_NOT_FOUND", "message": f"Extension pack {pack_id} not found"},
        )

    # Check name uniqueness if updating name
    if request.name and request.name != existing.name:
        name_check = await ExtensionPackRepository.get_by_name(request.name)
        if name_check:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "PACK_EXISTS",
                    "message": f"Extension pack with name '{request.name}' already exists",
                },
            )

    extensions_data = [e.model_dump() for e in request.extensions] if request.extensions else None

    pack = await ExtensionPackRepository.update(
        pack_id=pack_id,
        name=request.name,
        description=request.description,
        extensions=extensions_data,
        enabled=request.enabled,
    )

    if not pack:
        raise HTTPException(
            status_code=500,
            detail={"code": "UPDATE_FAILED", "message": "Failed to update extension pack"},
        )

    return ExtensionPackResponse(
        id=pack.id,
        name=pack.name,
        description=pack.description,
        extensions=[ExtensionConfig(**e) for e in pack.extensions],
        enabled=pack.enabled,
        created_at=pack.created_at,
        updated_at=pack.updated_at,
    )


# ============================================================================
# Delete Extension Pack
# ============================================================================


@router.delete("/extension-packs/{pack_id}", status_code=204)
async def delete_extension_pack(pack_id: str) -> None:
    """
    Delete an extension pack.

    Args:
        pack_id: UUID of the extension pack
    """
    existing = await ExtensionPackRepository.get_by_id(pack_id)
    if not existing:
        raise HTTPException(
            status_code=404,
            detail={"code": "PACK_NOT_FOUND", "message": f"Extension pack {pack_id} not found"},
        )

    deleted = await ExtensionPackRepository.delete(pack_id)
    if not deleted:
        raise HTTPException(
            status_code=500,
            detail={"code": "DELETE_FAILED", "message": "Failed to delete extension pack"},
        )


# ============================================================================
# Profile Extension Pack Associations
# ============================================================================


@router.get("/profiles/{profile_id}/extension-packs", response_model=list[ExtensionPackResponse])
async def get_profile_extension_packs(
    profile_id: str,
    enabled_only: bool = Query(True, description="Only return enabled packs"),
) -> list[ExtensionPackResponse]:
    """
    Get all extension packs attached to a profile.

    Args:
        profile_id: UUID of the profile
        enabled_only: Only return enabled packs

    Returns:
        List of extension packs
    """
    # Verify profile exists
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    packs = await ExtensionPackRepository.get_profile_packs(
        profile_id=profile_id,
        enabled_only=enabled_only,
    )

    return [
        ExtensionPackResponse(
            id=p.id,
            name=p.name,
            description=p.description,
            extensions=[ExtensionConfig(**e) for e in p.extensions],
            enabled=p.enabled,
            created_at=p.created_at,
            updated_at=p.updated_at,
        )
        for p in packs
    ]


@router.post("/profiles/{profile_id}/extension-packs/{pack_id}", status_code=201)
async def attach_extension_pack(
    profile_id: str,
    pack_id: str,
    request: AttachRequest = AttachRequest(),
) -> dict[str, str]:
    """
    Attach an extension pack to a profile.

    Args:
        profile_id: UUID of the profile
        pack_id: UUID of the extension pack
        request: Attach options

    Returns:
        Status confirmation
    """
    # Verify profile exists
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    # Verify pack exists
    pack = await ExtensionPackRepository.get_by_id(pack_id)
    if not pack:
        raise HTTPException(
            status_code=404,
            detail={"code": "PACK_NOT_FOUND", "message": f"Extension pack {pack_id} not found"},
        )

    success = await ExtensionPackRepository.attach_to_profile(
        profile_id=profile_id,
        pack_id=pack_id,
        enabled=request.enabled,
    )

    if not success:
        raise HTTPException(
            status_code=500,
            detail={"code": "ATTACH_FAILED", "message": "Failed to attach extension pack"},
        )

    return {"status": "attached", "profile_id": profile_id, "pack_id": pack_id}


@router.delete("/profiles/{profile_id}/extension-packs/{pack_id}", status_code=204)
async def detach_extension_pack(
    profile_id: str,
    pack_id: str,
) -> None:
    """
    Detach an extension pack from a profile.

    Args:
        profile_id: UUID of the profile
        pack_id: UUID of the extension pack
    """
    # Verify profile exists
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    # Verify pack exists
    pack = await ExtensionPackRepository.get_by_id(pack_id)
    if not pack:
        raise HTTPException(
            status_code=404,
            detail={"code": "PACK_NOT_FOUND", "message": f"Extension pack {pack_id} not found"},
        )

    detached = await ExtensionPackRepository.detach_from_profile(
        profile_id=profile_id,
        pack_id=pack_id,
    )

    if not detached:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "NOT_ATTACHED",
                "message": f"Extension pack {pack_id} is not attached to profile {profile_id}",
            },
        )
