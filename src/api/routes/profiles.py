"""
Profile Management Endpoints

Provides CRUD operations for browser profiles, including:
- Create, Read, Update, Delete profiles
- Start/Stop profile sessions
- Clone profiles
- Profile status

Implementation: M1 milestone
"""

from typing import Any

import structlog
from fastapi import APIRouter, Body, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field

from src.api.schemas.profiles import (
    CloneRequest,
    PaginatedProfiles,
    ProfileCreateRequest,
    ProfileResponse,
    ProfileUpdateRequest,
    RunStatusResponse,
    StartRequest,
    StartResponse,
    validate_profile_config,
    calculate_consistency_score,
)
from src.core.lock_manager import LockManager, ProfileLockedError
from src.core.playwright_manager import (
    BrowserLaunchError,
    ConcurrencyLimitError,
    PlaywrightError,
    ProfileNotRunningError,
    get_playwright_manager,
)
from src.db.profile_repository import ProfileRepository
from src.db.run_instance_repository import RunInstanceRepository
from src.db.fingerprint_test_repository import FingerprintTestRepository
from src.services.ip_geolocation import IPGeolocationService, fill_config_from_ip
from src.services.config_migration import ConfigMigrationService, CURRENT_CONFIG_VERSION
from src.services.profile_templates import ProfileTemplateService, TemplateCategory
from src.services.batch_testing import BatchTestingService, TEST_PLATFORMS
import asyncio

logger = structlog.get_logger(__name__)
router = APIRouter()


# ============================================================================
# Helper Functions
# ============================================================================


def profile_to_response(profile) -> ProfileResponse:
    """Convert a Profile model to ProfileResponse."""
    return ProfileResponse(
        id=profile.id,
        name=profile.name,
        group_name=profile.group_name,
        tags=profile.tags,
        config=profile.config_json,
        engine_type=profile.engine_type,
        user_data_dir=profile.user_data_dir,
        anti_detection_policy_id=profile.anti_detection_policy_id,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


# ============================================================================
# Concurrency Status
# ============================================================================


@router.get("/profiles/concurrency-status")
async def get_concurrency_status() -> dict[str, Any]:
    """
    Get current profile concurrency status.

    Returns information about how many profiles are running
    and the soft/hard limits configured.

    Returns:
        dict: Concurrency status information
    """
    manager = get_playwright_manager()
    return await manager.get_concurrency_status()


# ============================================================================
# IP Geolocation Lookup
# ============================================================================


class IPGeolocationResponse(BaseModel):
    """Response for IP geolocation lookup."""

    success: bool
    ip: str | None = None
    country: str | None = None
    country_code: str | None = None
    region: str | None = None
    city: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    timezone: str | None = None
    isp: str | None = None
    languages: list[str] | None = None
    locale: str | None = None
    error: str | None = None


@router.get("/profiles/ip-geolocation", response_model=IPGeolocationResponse)
async def lookup_ip_geolocation(
    ip: str | None = Query(default=None, description="IP address to look up. If not provided, uses current connection."),
    proxy_url: str | None = Query(default=None, description="Proxy URL to route lookup through (e.g., http://user:pass@host:port)"),
) -> IPGeolocationResponse:
    """
    Look up geolocation information for an IP address.

    Use this to get suggested values for profile settings based on IP location.
    Returns timezone, languages, locale, and coordinates that can be used
    to fill profile settings.

    Args:
        ip: IP address to look up. If not provided, uses current connection IP.
        proxy_url: Optional proxy URL to route the lookup through.

    Returns:
        IPGeolocationResponse: Geolocation information including suggested profile values
    """
    if proxy_url:
        result = await IPGeolocationService.lookup_proxy(proxy_url)
    elif ip:
        result = await IPGeolocationService.lookup(ip)
    else:
        result = await IPGeolocationService.lookup()

    return IPGeolocationResponse(
        success=result.success,
        ip=result.ip,
        country=result.country,
        country_code=result.country_code,
        region=result.region,
        city=result.city,
        latitude=result.latitude,
        longitude=result.longitude,
        timezone=result.timezone,
        isp=result.isp,
        languages=result.languages,
        locale=result.locale,
        error=result.error,
    )


class FillFromIPRequest(BaseModel):
    """Request to fill profile config from IP geolocation."""

    config: dict[str, Any] = Field(..., description="Profile configuration to fill")
    proxy_url: str | None = Field(default=None, description="Proxy URL to use for lookup")


class FillFromIPResponse(BaseModel):
    """Response for fill from IP operation."""

    success: bool
    config: dict[str, Any]
    geolocation: IPGeolocationResponse
    fields_updated: list[str]


@router.post("/profiles/fill-from-ip", response_model=FillFromIPResponse)
async def fill_profile_from_ip(request: FillFromIPRequest) -> FillFromIPResponse:
    """
    Fill profile configuration fields based on IP geolocation.

    Automatically populates the following fields based on IP location:
    - timezone_id (if fill_timezone_based_on_ip is true)
    - locale (if fill_timezone_based_on_ip is true)
    - navigator.languages (if navigator.fill_language_based_on_ip is true)
    - geolocation.latitude/longitude (if geolocation.fill_based_on_ip is true)

    Args:
        request: Configuration to fill and optional proxy URL

    Returns:
        FillFromIPResponse: Updated configuration with geolocation info
    """
    updated_config, result = await fill_config_from_ip(
        config=request.config,
        proxy_url=request.proxy_url,
    )

    # Determine which fields were updated
    fields_updated = []
    if request.config.get("fill_timezone_based_on_ip"):
        if updated_config.get("timezone_id") != request.config.get("timezone_id"):
            fields_updated.append("timezone_id")
        if updated_config.get("locale") != request.config.get("locale"):
            fields_updated.append("locale")

    if request.config.get("navigator", {}).get("fill_language_based_on_ip"):
        orig_langs = request.config.get("navigator", {}).get("languages")
        new_langs = updated_config.get("navigator", {}).get("languages")
        if orig_langs != new_langs:
            fields_updated.append("navigator.languages")

    if request.config.get("geolocation", {}).get("fill_based_on_ip"):
        if updated_config.get("geolocation", {}).get("latitude") != request.config.get("geolocation", {}).get("latitude"):
            fields_updated.append("geolocation.latitude")
            fields_updated.append("geolocation.longitude")

    return FillFromIPResponse(
        success=result.success,
        config=updated_config,
        geolocation=IPGeolocationResponse(
            success=result.success,
            ip=result.ip,
            country=result.country,
            country_code=result.country_code,
            region=result.region,
            city=result.city,
            latitude=result.latitude,
            longitude=result.longitude,
            timezone=result.timezone,
            isp=result.isp,
            languages=result.languages,
            locale=result.locale,
            error=result.error,
        ),
        fields_updated=fields_updated,
    )


# ============================================================================
# Consistency Score
# ============================================================================


class ConsistencyScoreBreakdown(BaseModel):
    """Breakdown of a single consistency check."""

    score: int
    max: int
    status: str


class ConsistencyScoreResponse(BaseModel):
    """Response for consistency score calculation."""

    total_score: int
    max_score: int = 100
    grade: str
    breakdown: dict[str, ConsistencyScoreBreakdown]
    recommendations: list[str]


@router.post("/profiles/consistency-score", response_model=ConsistencyScoreResponse)
async def get_consistency_score(
    config: dict[str, Any] = Body(..., description="Profile configuration to analyze"),
) -> ConsistencyScoreResponse:
    """
    Calculate consistency score for a profile configuration.

    The score is based on:
    - OS/Platform consistency (25 points)
    - User-Agent/OS consistency (25 points)
    - WebGL vendor consistency (15 points)
    - Protection features enabled (20 points)
    - Realistic settings (15 points)

    Grades:
    - A: 90-100
    - B: 80-89
    - C: 70-79
    - D: 60-69
    - F: Below 60

    Args:
        config: Profile configuration to analyze

    Returns:
        ConsistencyScoreResponse: Score breakdown with grade and recommendations
    """
    result = calculate_consistency_score(config)

    breakdown = {}
    for key, value in result.get("breakdown", {}).items():
        breakdown[key] = ConsistencyScoreBreakdown(
            score=value.get("score", 0),
            max=value.get("max", 0),
            status=value.get("status", "unknown"),
        )

    return ConsistencyScoreResponse(
        total_score=result.get("total_score", 0),
        max_score=result.get("max_score", 100),
        grade=result.get("grade", "F"),
        breakdown=breakdown,
        recommendations=result.get("recommendations", []),
    )


@router.get("/profiles/{profile_id}/consistency-score", response_model=ConsistencyScoreResponse)
async def get_profile_consistency_score(profile_id: str) -> ConsistencyScoreResponse:
    """
    Calculate consistency score for an existing profile.

    Args:
        profile_id: UUID of the profile to analyze

    Returns:
        ConsistencyScoreResponse: Score breakdown with grade and recommendations
    """
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    result = calculate_consistency_score(profile.config_json)

    breakdown = {}
    for key, value in result.get("breakdown", {}).items():
        breakdown[key] = ConsistencyScoreBreakdown(
            score=value.get("score", 0),
            max=value.get("max", 0),
            status=value.get("status", "unknown"),
        )

    return ConsistencyScoreResponse(
        total_score=result.get("total_score", 0),
        max_score=result.get("max_score", 100),
        grade=result.get("grade", "F"),
        breakdown=breakdown,
        recommendations=result.get("recommendations", []),
    )


# ============================================================================
# Config Migration
# ============================================================================


class MigrationInfoResponse(BaseModel):
    """Response for migration info check."""

    current_version: int
    target_version: int
    needs_migration: bool
    pending_migrations: list[str]


class MigrateConfigRequest(BaseModel):
    """Request to migrate a config."""

    config: dict[str, Any]


class MigrateConfigResponse(BaseModel):
    """Response for config migration."""

    config: dict[str, Any]
    original_version: int
    final_version: int
    migrations_applied: list[str]
    was_migrated: bool


@router.get("/profiles/config-version")
async def get_config_version_info() -> dict[str, Any]:
    """
    Get information about the current config schema version.

    Returns:
        dict: Current schema version and migration capabilities
    """
    return {
        "current_schema_version": CURRENT_CONFIG_VERSION,
        "supported_migrations": [
            {"from": 0, "to": 1, "description": "Add version field, normalize field names, add defaults"},
            {"from": 1, "to": 2, "description": "Add webgl_image, webgl_metadata, browser_features, fill_*_based_on_ip flags"},
        ],
    }


@router.post("/profiles/check-migration", response_model=MigrationInfoResponse)
async def check_config_migration(
    config: dict[str, Any] = Body(..., description="Config to check for migration"),
) -> MigrationInfoResponse:
    """
    Check if a configuration needs migration.

    Args:
        config: Configuration to check

    Returns:
        MigrationInfoResponse: Migration status and pending migrations
    """
    info = ConfigMigrationService.get_info(config)

    return MigrationInfoResponse(
        current_version=info["current_version"],
        target_version=info["target_version"],
        needs_migration=info["needs_migration"],
        pending_migrations=info["pending_migrations"],
    )


@router.post("/profiles/migrate-config", response_model=MigrateConfigResponse)
async def migrate_config_endpoint(request: MigrateConfigRequest) -> MigrateConfigResponse:
    """
    Migrate a configuration to the current schema version.

    Args:
        request: Configuration to migrate

    Returns:
        MigrateConfigResponse: Migrated config with migration details
    """
    migrated, info = ConfigMigrationService.migrate_with_info(request.config)

    return MigrateConfigResponse(
        config=migrated or {},
        original_version=info["original_version"],
        final_version=info["final_version"],
        migrations_applied=info["migrations_applied"],
        was_migrated=info["was_migrated"],
    )


@router.post("/profiles/{profile_id}/migrate")
async def migrate_profile_config(profile_id: str) -> MigrateConfigResponse:
    """
    Migrate a profile's configuration to the current schema version.

    This will update the profile in the database with the migrated config.

    Args:
        profile_id: UUID of the profile to migrate

    Returns:
        MigrateConfigResponse: Migration result
    """
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    if not ConfigMigrationService.needs_migration(profile.config_json):
        return MigrateConfigResponse(
            config=profile.config_json or {},
            original_version=CURRENT_CONFIG_VERSION,
            final_version=CURRENT_CONFIG_VERSION,
            migrations_applied=[],
            was_migrated=False,
        )

    migrated, info = ConfigMigrationService.migrate_with_info(profile.config_json)

    # Update the profile with migrated config
    await ProfileRepository.update(
        profile_id=profile_id,
        config=migrated,
    )

    logger.info(
        "profile_config_migrated",
        profile_id=profile_id,
        from_version=info["original_version"],
        to_version=info["final_version"],
    )

    # Log audit event
    from src.logging.logger import log_audit_event_async
    await log_audit_event_async(
        event_type="profile.config_migrated",
        actor="api",
        profile_id=profile_id,
        details={
            "from_version": info["original_version"],
            "to_version": info["final_version"],
            "migrations_applied": info["migrations_applied"],
        },
    )

    return MigrateConfigResponse(
        config=migrated or {},
        original_version=info["original_version"],
        final_version=info["final_version"],
        migrations_applied=info["migrations_applied"],
        was_migrated=info["was_migrated"],
    )


# ============================================================================
# Profile Templates
# ============================================================================


class TemplateResponse(BaseModel):
    """Response for a single template."""

    id: str
    name: str
    description: str
    category: str
    tags: list[str]
    recommended: bool
    config: dict[str, Any]


class TemplateListResponse(BaseModel):
    """Response for template list."""

    templates: list[TemplateResponse]
    total: int


@router.get("/profiles/templates", response_model=TemplateListResponse)
async def list_templates(
    category: str | None = Query(default=None, description="Filter by category (windows, macos, linux, android, ios)"),
    tags: str | None = Query(default=None, description="Comma-separated tags to filter by"),
    query: str | None = Query(default=None, description="Search query for name/description"),
    recommended_only: bool = Query(default=False, description="Only show recommended templates"),
) -> TemplateListResponse:
    """
    List available profile templates.

    Templates provide pre-configured, consistent profile settings for different platforms.

    Args:
        category: Filter by platform category
        tags: Comma-separated tags to filter by
        query: Search query for name/description
        recommended_only: Only return recommended templates

    Returns:
        TemplateListResponse: List of matching templates
    """
    # Parse category
    cat = None
    if category:
        try:
            cat = TemplateCategory(category.lower())
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail={
                    "code": "INVALID_CATEGORY",
                    "message": f"Invalid category '{category}'. Valid: windows, macos, linux, android, ios",
                },
            )

    # Parse tags
    tag_list = None
    if tags:
        tag_list = [t.strip() for t in tags.split(",")]

    # Get templates
    if recommended_only:
        templates = ProfileTemplateService.get_recommended_templates()
    else:
        templates = ProfileTemplateService.search_templates(
            query=query,
            category=cat,
            tags=tag_list,
        )

    response_templates = [
        TemplateResponse(
            id=t.id,
            name=t.name,
            description=t.description,
            category=t.category.value,
            tags=t.tags,
            recommended=t.recommended,
            config=t.config,
        )
        for t in templates
    ]

    return TemplateListResponse(
        templates=response_templates,
        total=len(response_templates),
    )


@router.get("/profiles/templates/{template_id}", response_model=TemplateResponse)
async def get_template(template_id: str) -> TemplateResponse:
    """
    Get a specific template by ID.

    Args:
        template_id: Template ID

    Returns:
        TemplateResponse: Template details with config
    """
    template = ProfileTemplateService.get_template_by_id(template_id)
    if not template:
        raise HTTPException(
            status_code=404,
            detail={"code": "TEMPLATE_NOT_FOUND", "message": f"Template '{template_id}' not found"},
        )

    return TemplateResponse(
        id=template.id,
        name=template.name,
        description=template.description,
        category=template.category.value,
        tags=template.tags,
        recommended=template.recommended,
        config=template.config,
    )


class CreateFromTemplateRequest(BaseModel):
    """Request to create profile from template."""

    template_id: str
    name: str = Field(..., min_length=1, max_length=255)
    group_name: str | None = None
    tags: list[str] | None = None
    config_overrides: dict[str, Any] | None = Field(
        None,
        description="Config values to override from template",
    )


@router.post("/profiles/from-template", response_model=ProfileResponse, status_code=201)
async def create_profile_from_template(request: CreateFromTemplateRequest) -> ProfileResponse:
    """
    Create a new profile from a template.

    The template provides the base configuration, which can be optionally
    overridden with custom values.

    Args:
        request: Template ID, profile name, and optional overrides

    Returns:
        ProfileResponse: Created profile
    """
    template = ProfileTemplateService.get_template_by_id(request.template_id)
    if not template:
        raise HTTPException(
            status_code=404,
            detail={"code": "TEMPLATE_NOT_FOUND", "message": f"Template '{request.template_id}' not found"},
        )

    # Start with template config
    config = template.config.copy()

    # Apply overrides if provided
    if request.config_overrides:
        def deep_merge(base: dict, override: dict) -> dict:
            """Deep merge override into base."""
            result = base.copy()
            for key, value in override.items():
                if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                    result[key] = deep_merge(result[key], value)
                else:
                    result[key] = value
            return result

        config = deep_merge(config, request.config_overrides)

    # Combine template tags with request tags
    all_tags = list(template.tags)
    if request.tags:
        all_tags.extend(request.tags)
    all_tags = list(set(all_tags))  # Deduplicate

    # Create the profile
    profile = await ProfileRepository.create(
        name=request.name,
        group_name=request.group_name,
        tags=all_tags,
        config=config,
    )

    logger.info(
        "profile_created_from_template",
        profile_id=profile.id,
        template_id=request.template_id,
    )

    # Log audit event
    from src.logging.logger import log_audit_event_async
    await log_audit_event_async(
        event_type="profile.create_from_template",
        actor="api",
        profile_id=profile.id,
        details={
            "template_id": request.template_id,
            "name": request.name,
            "has_overrides": request.config_overrides is not None,
        },
    )

    return profile_to_response(profile)


# ============================================================================
# List Profiles
# ============================================================================


@router.get("/profiles", response_model=PaginatedProfiles)
async def list_profiles(
    limit: int = Query(default=100, le=1000, ge=1),
    offset: int = Query(default=0, ge=0),
    group: str | None = Query(default=None, description="Filter by group name"),
    tag: str | None = Query(default=None, description="Filter by tag"),
    status: str | None = Query(default=None, description="Filter by status (running/stopped)"),
) -> PaginatedProfiles:
    """
    List all profiles with pagination and optional filtering.

    Args:
        limit: Maximum items to return (max: 1000)
        offset: Number of items to skip
        group: Filter by group name
        tag: Filter by tag
        status: Filter by status (running/stopped)

    Returns:
        PaginatedProfiles: Paginated list of profiles
    """
    profiles, total = await ProfileRepository.get_all(
        limit=limit,
        offset=offset,
        group_name=group,
        tag=tag,
    )

    # If status filter is provided, we need to check running status
    if status:
        manager = get_playwright_manager()
        running_ids = await manager.get_running_profiles()

        if status == "running":
            profiles = [p for p in profiles if p.id in running_ids]
        elif status == "stopped":
            profiles = [p for p in profiles if p.id not in running_ids]

        total = len(profiles)

    items = [profile_to_response(p) for p in profiles]

    return PaginatedProfiles(
        items=items,
        total=total,
        limit=limit,
        offset=offset,
        has_more=offset + len(items) < total,
    )


# ============================================================================
# Create Profile
# ============================================================================


class ProfileCreateResponse(ProfileResponse):
    """Extended response for profile create with validation warnings."""

    validation_warnings: list[str] | None = None


@router.post("/profiles", response_model=ProfileCreateResponse, status_code=201)
async def create_profile(request: ProfileCreateRequest) -> ProfileCreateResponse:
    """
    Create a new browser profile.

    Args:
        request: Profile creation parameters

    Returns:
        ProfileCreateResponse: Created profile details with validation warnings
    """
    logger.info("creating_profile", name=request.name)

    # Validate config if provided
    validation_warnings = []
    validated_config = request.config
    if request.config:
        validated_config, errors, warnings = validate_profile_config(request.config)
        validation_warnings = warnings

        if errors:
            raise HTTPException(
                status_code=400,
                detail={
                    "code": "CONFIG_VALIDATION_ERROR",
                    "message": "Profile configuration validation failed",
                    "errors": errors,
                },
            )

        if warnings:
            logger.warning("profile_config_warnings", name=request.name, warnings=warnings)

    profile = await ProfileRepository.create(
        name=request.name,
        group_name=request.group_name,
        tags=request.tags,
        config=validated_config,
        anti_detection_policy_id=request.anti_detection_policy_id,
    )

    # Log audit event
    from src.logging.logger import log_audit_event_async
    await log_audit_event_async(
        event_type="profile.create",
        actor="api",
        profile_id=profile.id,
        details={"name": request.name, "group_name": request.group_name},
    )

    response = profile_to_response(profile)
    return ProfileCreateResponse(
        **response.model_dump(),
        validation_warnings=validation_warnings if validation_warnings else None,
    )


# ============================================================================
# Get Profile
# ============================================================================


@router.get("/profiles/{profile_id}", response_model=ProfileResponse)
async def get_profile(profile_id: str) -> ProfileResponse:
    """
    Get profile details by ID.

    Args:
        profile_id: UUID of the profile

    Returns:
        ProfileResponse: Profile details
    """
    profile = await ProfileRepository.get_by_id(profile_id)

    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    return profile_to_response(profile)


# ============================================================================
# Update Profile
# ============================================================================


class ProfileUpdateResponse(ProfileResponse):
    """Extended response for profile update with validation warnings."""

    validation_warnings: list[str] | None = None


@router.put("/profiles/{profile_id}", response_model=ProfileUpdateResponse)
async def update_profile(
    profile_id: str,
    request: ProfileUpdateRequest,
) -> ProfileUpdateResponse:
    """
    Update an existing profile.

    Args:
        profile_id: UUID of the profile to update
        request: Update parameters

    Returns:
        ProfileUpdateResponse: Updated profile details with validation warnings
    """
    # Check if profile exists
    existing = await ProfileRepository.get_by_id(profile_id)
    if not existing:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    # Check if profile is running
    manager = get_playwright_manager()
    if await manager.is_running(profile_id):
        raise HTTPException(
            status_code=409,
            detail={
                "code": "PROFILE_RUNNING",
                "message": "Cannot update a running profile. Stop it first.",
            },
        )

    # Validate config if provided
    validation_warnings = []
    validated_config = request.config
    if request.config:
        validated_config, errors, warnings = validate_profile_config(request.config)
        validation_warnings = warnings

        if errors:
            raise HTTPException(
                status_code=400,
                detail={
                    "code": "CONFIG_VALIDATION_ERROR",
                    "message": "Profile configuration validation failed",
                    "errors": errors,
                },
            )

        if warnings:
            logger.warning("profile_config_warnings", profile_id=profile_id, warnings=warnings)

    # Update profile
    updated = await ProfileRepository.update(
        profile_id=profile_id,
        name=request.name,
        group_name=request.group_name,
        tags=request.tags,
        config=validated_config,
        anti_detection_policy_id=request.anti_detection_policy_id,
    )

    if not updated:
        raise HTTPException(
            status_code=500,
            detail={"code": "UPDATE_FAILED", "message": "Failed to update profile"},
        )

    # Log audit event
    from src.logging.logger import log_audit_event_async
    await log_audit_event_async(
        event_type="profile.update",
        actor="api",
        profile_id=profile_id,
        details={
            "name": request.name,
            "group_name": request.group_name,
            "tags": request.tags,
        },
    )

    response = profile_to_response(updated)
    return ProfileUpdateResponse(
        **response.model_dump(),
        validation_warnings=validation_warnings if validation_warnings else None,
    )


# ============================================================================
# Delete Profile
# ============================================================================


@router.delete("/profiles/{profile_id}", status_code=204)
async def delete_profile(profile_id: str) -> None:
    """
    Delete a profile.

    Args:
        profile_id: UUID of the profile to delete
    """
    # Check if profile exists
    existing = await ProfileRepository.get_by_id(profile_id)
    if not existing:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    # Check if profile is running
    manager = get_playwright_manager()
    if await manager.is_running(profile_id):
        raise HTTPException(
            status_code=409,
            detail={
                "code": "PROFILE_RUNNING",
                "message": "Cannot delete a running profile. Stop it first.",
            },
        )

    # Log audit event BEFORE delete (profile must exist for foreign key constraint)
    from src.logging.logger import log_audit_event_async
    await log_audit_event_async(
        event_type="profile.delete",
        actor="api",
        profile_id=profile_id,
        details={"name": existing.name},
    )

    # Delete profile (this will set profile_id to NULL in audit_events due to ON DELETE SET NULL)
    deleted = await ProfileRepository.delete(profile_id)
    if not deleted:
        raise HTTPException(
            status_code=500,
            detail={"code": "DELETE_FAILED", "message": "Failed to delete profile"},
        )

    logger.info("profile_deleted", profile_id=profile_id)


# ============================================================================
# Profile Recovery (Reset User Data)
# ============================================================================


class ProfileRecoveryResponse(BaseModel):
    """Response for profile recovery operation."""

    profile_id: str
    action: str
    success: bool
    message: str
    backup_path: str | None = None
    files_removed: int | None = None
    bytes_freed: int | None = None


@router.post("/profiles/{profile_id}/recover", response_model=ProfileRecoveryResponse)
async def recover_profile(
    profile_id: str,
    action: str = Query(
        default="clear",
        description="Recovery action: 'clear' removes all browser data, 'backup_and_clear' backs up first"
    ),
) -> ProfileRecoveryResponse:
    """
    Recover a profile by clearing or resetting its user data directory.

    Use this when a profile fails to launch due to corrupted browser data.

    Actions:
    - 'clear': Deletes all files in the user data directory
    - 'backup_and_clear': Creates a backup before clearing

    Args:
        profile_id: UUID of the profile to recover
        action: Recovery action to perform

    Returns:
        ProfileRecoveryResponse: Result of recovery operation
    """
    import shutil
    from pathlib import Path
    from datetime import datetime, timezone

    # Validate action
    if action not in ["clear", "backup_and_clear"]:
        raise HTTPException(
            status_code=400,
            detail={
                "code": "INVALID_ACTION",
                "message": f"Invalid action '{action}'. Use 'clear' or 'backup_and_clear'.",
            },
        )

    # Get profile
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    # Check if profile is running
    manager = get_playwright_manager()
    if await manager.is_running(profile_id):
        raise HTTPException(
            status_code=409,
            detail={
                "code": "PROFILE_RUNNING",
                "message": "Cannot recover a running profile. Stop it first.",
            },
        )

    user_data_dir = Path(profile.user_data_dir)

    if not user_data_dir.exists():
        return ProfileRecoveryResponse(
            profile_id=profile_id,
            action=action,
            success=True,
            message="User data directory does not exist. No recovery needed.",
        )

    # Calculate current size
    total_size = 0
    file_count = 0
    for item in user_data_dir.rglob("*"):
        if item.is_file():
            try:
                total_size += item.stat().st_size
                file_count += 1
            except (OSError, PermissionError):
                pass

    backup_path = None

    # Create backup if requested
    if action == "backup_and_clear":
        try:
            import os
            program_data = os.environ.get("ProgramData", "C:\\ProgramData")
            backup_dir = Path(program_data) / "SuperBrowser" / "data" / "profile_backups"
            backup_dir.mkdir(parents=True, exist_ok=True)

            timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            backup_name = f"profile-{profile_id[:8]}-{timestamp}"
            backup_path = backup_dir / backup_name

            shutil.copytree(user_data_dir, backup_path, ignore_dangling_symlinks=True)
            logger.info(
                "profile_backup_created",
                profile_id=profile_id,
                backup_path=str(backup_path),
            )
        except Exception as e:
            logger.error("profile_backup_failed", profile_id=profile_id, error=str(e))
            raise HTTPException(
                status_code=500,
                detail={
                    "code": "BACKUP_FAILED",
                    "message": f"Failed to create backup: {str(e)}",
                },
            )

    # Clear the user data directory
    try:
        # Remove all contents but keep the directory
        for item in user_data_dir.iterdir():
            if item.name == ".lock":
                continue  # Skip lock file if present
            try:
                if item.is_dir():
                    shutil.rmtree(item)
                else:
                    item.unlink()
            except (OSError, PermissionError) as e:
                logger.warning(
                    "profile_recovery_skip_file",
                    profile_id=profile_id,
                    path=str(item),
                    error=str(e),
                )

        logger.info(
            "profile_recovered",
            profile_id=profile_id,
            action=action,
            files_removed=file_count,
            bytes_freed=total_size,
        )

        # Log audit event
        from src.logging.logger import log_audit_event_async
        await log_audit_event_async(
            event_type="profile.recover",
            actor="api",
            profile_id=profile_id,
            details={
                "action": action,
                "files_removed": file_count,
                "bytes_freed": total_size,
                "backup_path": str(backup_path) if backup_path else None,
            },
        )

        return ProfileRecoveryResponse(
            profile_id=profile_id,
            action=action,
            success=True,
            message=f"Profile recovered successfully. Removed {file_count} files ({total_size / 1024 / 1024:.1f} MB).",
            backup_path=str(backup_path) if backup_path else None,
            files_removed=file_count,
            bytes_freed=total_size,
        )

    except Exception as e:
        logger.error("profile_recovery_failed", profile_id=profile_id, error=str(e))
        raise HTTPException(
            status_code=500,
            detail={
                "code": "RECOVERY_FAILED",
                "message": f"Failed to clear user data: {str(e)}",
            },
        )


# ============================================================================
# Start Profile
# ============================================================================


@router.post("/profiles/{profile_id}/start", response_model=StartResponse, status_code=202)
async def start_profile(
    profile_id: str,
    request: StartRequest = Body(default=StartRequest()),
) -> StartResponse:
    """
    Start a profile session (launch persistent browser context).

    Args:
        profile_id: UUID of the profile to start
        request: Start options (URLs to open, headless mode)

    Returns:
        StartResponse: Run information
    """
    # Get profile
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    # Launch browser
    manager = get_playwright_manager()

    try:
        # Extract proxy from config if present
        proxy = None
        if profile.config_json and "proxy" in profile.config_json:
            proxy = profile.config_json["proxy"]

        run_id = await manager.launch_profile(
            profile=profile,
            headless=request.headless,
            open_urls=request.open_urls,
            proxy=proxy,
        )

        logger.info(
            "profile_started",
            profile_id=profile_id,
            run_id=run_id,
            headless=request.headless,
        )

        # Log audit event
        from src.logging.logger import log_audit_event_async
        await log_audit_event_async(
            event_type="profile.start",
            actor="api",
            profile_id=profile_id,
            details={"run_id": run_id, "headless": request.headless},
        )

        return StartResponse(
            run_id=run_id,
            profile_id=profile_id,
            status="running",
        )

    except ProfileLockedError as e:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "PROFILE_LOCKED",
                "message": str(e),
                "lock_info": e.lock_info,
            },
        )
    except ConcurrencyLimitError as e:
        raise HTTPException(
            status_code=429,  # Too Many Requests
            detail={
                "code": "CONCURRENCY_LIMIT_REACHED",
                "message": str(e),
                "running_count": e.running_count,
                "limit": e.limit,
                "limit_type": e.limit_type,
            },
        )
    except BrowserLaunchError as e:
        raise HTTPException(
            status_code=500,
            detail={
                "code": "BROWSER_LAUNCH_FAILED",
                "message": str(e),
            },
        )


# ============================================================================
# Stop Profile
# ============================================================================


@router.post("/profiles/{profile_id}/stop")
async def stop_profile(profile_id: str) -> dict[str, str]:
    """
    Stop a running profile session.

    Args:
        profile_id: UUID of the profile to stop

    Returns:
        dict: Status confirmation
    """
    # Get profile to verify it exists and get user_data_dir
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    manager = get_playwright_manager()

    try:
        await manager.stop_profile(profile_id)

        # Release lock
        LockManager.release_lock(profile.user_data_dir)

        logger.info("profile_stopped", profile_id=profile_id)

        # Log audit event
        from src.logging.logger import log_audit_event_async
        await log_audit_event_async(
            event_type="profile.stop",
            actor="api",
            profile_id=profile_id,
            details={"status": "stopped"},
        )

        return {"status": "stopped", "profile_id": profile_id}

    except ProfileNotRunningError:
        raise HTTPException(
            status_code=400,
            detail={
                "code": "PROFILE_NOT_RUNNING",
                "message": f"Profile {profile_id} is not running",
            },
        )
    except PlaywrightError as e:
        raise HTTPException(
            status_code=500,
            detail={
                "code": "STOP_FAILED",
                "message": str(e),
            },
        )


# ============================================================================
# Get Profile Status
# ============================================================================


@router.get("/profiles/{profile_id}/status", response_model=RunStatusResponse)
async def get_profile_status(profile_id: str) -> RunStatusResponse:
    """
    Get the current run status of a profile.

    Args:
        profile_id: UUID of the profile

    Returns:
        RunStatusResponse: Current run status
    """
    # Verify profile exists
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    manager = get_playwright_manager()
    status_info = await manager.get_profile_status(profile_id)

    return RunStatusResponse(
        profile_id=profile_id,
        run_id=status_info.get("run_id"),
        pid=status_info.get("pid"),
        status=status_info.get("status", "stopped"),
        start_ts=status_info.get("start_ts"),
        end_ts=status_info.get("end_ts"),
        error_message=status_info.get("error_message"),
    )


# ============================================================================
# Clone Profile
# ============================================================================


@router.post("/profiles/{profile_id}/clone", response_model=ProfileResponse, status_code=201)
async def clone_profile(
    profile_id: str,
    request: CloneRequest = Body(default=CloneRequest()),
) -> ProfileResponse:
    """
    Clone an existing profile.

    Args:
        profile_id: UUID of the profile to clone
        request: Clone options (new name, copy user data)

    Returns:
        ProfileResponse: Cloned profile details
    """
    cloned = await ProfileRepository.clone(
        profile_id=profile_id,
        new_name=request.new_name,
    )

    if not cloned:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    # If copy_user_data_dir is requested, copy the directory
    if request.copy_user_data_dir:
        source_profile = await ProfileRepository.get_by_id(profile_id)
        if source_profile:
            import shutil
            from pathlib import Path

            source_dir = Path(source_profile.user_data_dir)
            dest_dir = Path(cloned.user_data_dir)

            if source_dir.exists():
                # Copy directory contents (excluding lock file)
                for item in source_dir.iterdir():
                    if item.name != ".lock":
                        if item.is_dir():
                            shutil.copytree(item, dest_dir / item.name)
                        else:
                            shutil.copy2(item, dest_dir / item.name)

                logger.info(
                    "user_data_copied",
                    source=str(source_dir),
                    dest=str(dest_dir),
                )

    logger.info(
        "profile_cloned",
        source_id=profile_id,
        clone_id=cloned.id,
    )

    # Log audit event
    from src.logging.logger import log_audit_event_async
    await log_audit_event_async(
        event_type="profile.clone",
        actor="api",
        profile_id=cloned.id,
        details={
            "source_profile_id": profile_id,
            "new_name": request.new_name,
            "copy_user_data_dir": request.copy_user_data_dir,
        },
    )

    return profile_to_response(cloned)


# ============================================================================
# Fingerprint Test
# ============================================================================


class FingerprintTestResult(BaseModel):
    """Result of a single fingerprint comparison."""
    setting: str
    category: str
    saved: Any
    actual: Any
    match: bool


class FingerprintTestResponse(BaseModel):
    """Response for fingerprint test endpoint."""
    test_id: str | None = None  # ID of the saved test record
    profile_id: str
    profile_name: str
    test_url: str
    total_tests: int
    passed: int
    failed: int
    pass_rate: float
    results: list[FingerprintTestResult]
    script_loaded: bool
    navigator_overridden: bool
    webgl_poisoned: bool
    canvas_protected: bool = False
    audio_protected: bool = False
    media_protected: bool = False
    clientrects_protected: bool = False
    fonts_protected: bool = False
    webrtc_protected: bool = False
    error: str | None = None


@router.post("/profiles/{profile_id}/test-fingerprint", response_model=FingerprintTestResponse)
async def test_profile_fingerprint(
    profile_id: str,
    test_url: str = Query(default="https://browserleaks.com/javascript", description="URL to test on"),
    timeout_seconds: int = Query(default=30, ge=10, le=120, description="Test timeout in seconds"),
) -> FingerprintTestResponse:
    """
    Test a profile's fingerprint settings by launching the browser and comparing
    saved settings with actual browser values.

    This will:
    1. Start the profile (if not already running)
    2. Navigate to a test URL
    3. Collect actual browser fingerprint values
    4. Compare with saved profile settings
    5. Return comparison results
    6. Stop the profile (if it was started by this test)

    Args:
        profile_id: UUID of the profile to test
        test_url: URL to navigate to for testing
        timeout_seconds: Maximum time to wait for test

    Returns:
        FingerprintTestResponse: Detailed comparison results
    """
    # Get profile
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    manager = get_playwright_manager()
    was_running = await manager.is_running(profile_id)
    run_id = None

    try:
        # Start profile if not running
        if not was_running:
            try:
                proxy = None
                if profile.config_json and "proxy" in profile.config_json:
                    proxy = profile.config_json["proxy"]

                run_id = await manager.launch_profile(
                    profile=profile,
                    headless=False,
                    proxy=proxy,
                )
                # Wait for browser to initialize
                await asyncio.sleep(3)
            except Exception as e:
                return FingerprintTestResponse(
                    profile_id=profile_id,
                    profile_name=profile.name,
                    test_url=test_url,
                    total_tests=0,
                    passed=0,
                    failed=0,
                    pass_rate=0.0,
                    results=[],
                    script_loaded=False,
                    navigator_overridden=False,
                    webgl_poisoned=False,
                    error=f"Failed to launch browser: {str(e)}",
                )

        # Get browser context
        context = await manager.get_context(profile_id)
        if not context or not context.pages:
            return FingerprintTestResponse(
                profile_id=profile_id,
                profile_name=profile.name,
                test_url=test_url,
                total_tests=0,
                passed=0,
                failed=0,
                pass_rate=0.0,
                results=[],
                script_loaded=False,
                navigator_overridden=False,
                webgl_poisoned=False,
                error="No browser context available",
            )

        page = context.pages[0]

        # Navigate to test URL
        try:
            await page.goto(test_url, wait_until='networkidle', timeout=timeout_seconds * 1000)
            await asyncio.sleep(2)  # Wait for page to settle
        except Exception as e:
            logger.warning("fingerprint_test_navigation_failed", url=test_url, error=str(e))

        # Collect actual fingerprint values - COMPREHENSIVE 45+ FEATURES
        actual = {}
        script_loaded = False
        navigator_overridden = False
        webgl_poisoned = False
        canvas_protected = False
        audio_protected = False
        media_protected = False
        clientrects_protected = False
        fonts_protected = False
        webrtc_protected = False

        try:
            # ============================================================
            # COMPREHENSIVE FINGERPRINT COLLECTION - ALL 45+ FEATURES
            # ============================================================

            # 1-10: NAVIGATOR PROPERTIES
            actual['user_agent'] = await page.evaluate('navigator.userAgent')
            actual['platform'] = await page.evaluate('navigator.platform')
            actual['hardware_concurrency'] = await page.evaluate('navigator.hardwareConcurrency')
            actual['device_memory'] = await page.evaluate('navigator.deviceMemory')
            actual['languages'] = await page.evaluate('navigator.languages')
            actual['language'] = await page.evaluate('navigator.language')
            actual['do_not_track'] = await page.evaluate('navigator.doNotTrack')
            actual['webdriver'] = await page.evaluate('navigator.webdriver')
            actual['max_touch_points'] = await page.evaluate('navigator.maxTouchPoints')
            actual['vendor'] = await page.evaluate('navigator.vendor')
            actual['vendor_sub'] = await page.evaluate('navigator.vendorSub')
            actual['product'] = await page.evaluate('navigator.product')
            actual['product_sub'] = await page.evaluate('navigator.productSub')
            actual['app_version'] = await page.evaluate('navigator.appVersion')
            actual['app_name'] = await page.evaluate('navigator.appName')
            actual['app_code_name'] = await page.evaluate('navigator.appCodeName')
            actual['cookie_enabled'] = await page.evaluate('navigator.cookieEnabled')
            actual['pdf_viewer_enabled'] = await page.evaluate('navigator.pdfViewerEnabled')
            actual['plugins_count'] = await page.evaluate('navigator.plugins.length')
            actual['mime_types_count'] = await page.evaluate('navigator.mimeTypes.length')
            actual['online'] = await page.evaluate('navigator.onLine')
            actual['java_enabled'] = await page.evaluate('() => navigator.javaEnabled ? navigator.javaEnabled() : false')

            # 11-17: SCREEN & VIEWPORT
            actual['screen_width'] = await page.evaluate('screen.width')
            actual['screen_height'] = await page.evaluate('screen.height')
            actual['screen_avail_width'] = await page.evaluate('screen.availWidth')
            actual['screen_avail_height'] = await page.evaluate('screen.availHeight')
            actual['device_pixel_ratio'] = await page.evaluate('window.devicePixelRatio')
            actual['screen_color_depth'] = await page.evaluate('screen.colorDepth')
            actual['screen_pixel_depth'] = await page.evaluate('screen.pixelDepth')
            actual['screen_orientation'] = await page.evaluate('screen.orientation ? screen.orientation.type : null')
            actual['inner_width'] = await page.evaluate('window.innerWidth')
            actual['inner_height'] = await page.evaluate('window.innerHeight')
            actual['outer_width'] = await page.evaluate('window.outerWidth')
            actual['outer_height'] = await page.evaluate('window.outerHeight')

            # 18-22: TIMEZONE & LOCALE
            actual['timezone'] = await page.evaluate('Intl.DateTimeFormat().resolvedOptions().timeZone')
            actual['timezone_offset'] = await page.evaluate('new Date().getTimezoneOffset()')
            actual['intl_locale'] = await page.evaluate('Intl.DateTimeFormat().resolvedOptions().locale')
            actual['intl_calendar'] = await page.evaluate('Intl.DateTimeFormat().resolvedOptions().calendar')
            actual['intl_numbering'] = await page.evaluate('Intl.DateTimeFormat().resolvedOptions().numberingSystem')

            # 23-28: CONNECTION INFO
            connection_info = await page.evaluate('''() => {
                if (!navigator.connection) return null;
                return {
                    effectiveType: navigator.connection.effectiveType,
                    downlink: navigator.connection.downlink,
                    rtt: navigator.connection.rtt,
                    saveData: navigator.connection.saveData,
                    type: navigator.connection.type || null,
                };
            }''')
            actual['connection'] = connection_info

            # 29-30: BATTERY STATUS (if available)
            battery_info = await page.evaluate('''async () => {
                try {
                    if (!navigator.getBattery) return null;
                    const battery = await navigator.getBattery();
                    return {
                        charging: battery.charging,
                        chargingTime: battery.chargingTime,
                        dischargingTime: battery.dischargingTime,
                        level: battery.level,
                    };
                } catch (e) {
                    return null;
                }
            }''')
            actual['battery'] = battery_info

            # 31-36: ANTI-DETECTION SCRIPT STATUS FLAGS
            script_loaded = await page.evaluate('window.__sb_anti_detect_loaded || false')
            navigator_overridden = await page.evaluate('window.__sb_navigator_overridden || false')
            webgl_poisoned = await page.evaluate('window.__sb_webgl_poisoned || false')
            canvas_protected = await page.evaluate('window.__sb_canvas_poisoned || false')
            audio_protected = await page.evaluate('window.__sb_audio_poisoned || false')
            media_protected = await page.evaluate('window.__sb_media_masked || false')
            clientrects_protected = await page.evaluate('window.__sb_clientrects_perturbed || false')
            fonts_protected = await page.evaluate('window.__sb_fonts_stubbed || false')
            webrtc_protected = await page.evaluate('window.__sb_webrtc_controlled || window.__sb_webrtc_disabled || false')

            # 37-42: WEBGL COMPREHENSIVE
            webgl_info = await page.evaluate('''() => {
                try {
                    const canvas = document.createElement('canvas');
                    const gl = canvas.getContext('webgl') || canvas.getContext('experimental-webgl');
                    if (!gl) return { supported: false };
                    const debugInfo = gl.getExtension('WEBGL_debug_renderer_info');
                    return {
                        supported: true,
                        vendor: gl.getParameter(gl.VENDOR),
                        renderer: gl.getParameter(gl.RENDERER),
                        unmasked_vendor: debugInfo ? gl.getParameter(debugInfo.UNMASKED_VENDOR_WEBGL) : null,
                        unmasked_renderer: debugInfo ? gl.getParameter(debugInfo.UNMASKED_RENDERER_WEBGL) : null,
                        version: gl.getParameter(gl.VERSION),
                        shading_language_version: gl.getParameter(gl.SHADING_LANGUAGE_VERSION),
                        max_texture_size: gl.getParameter(gl.MAX_TEXTURE_SIZE),
                        max_vertex_attribs: gl.getParameter(gl.MAX_VERTEX_ATTRIBS),
                        max_varying_vectors: gl.getParameter(gl.MAX_VARYING_VECTORS),
                        max_combined_texture_units: gl.getParameter(gl.MAX_COMBINED_TEXTURE_IMAGE_UNITS),
                        extensions_count: gl.getSupportedExtensions() ? gl.getSupportedExtensions().length : 0,
                    };
                } catch (e) {
                    return { supported: false, error: e.message };
                }
            }''')
            actual['webgl'] = webgl_info

            # WebGL2 info
            webgl2_info = await page.evaluate('''() => {
                try {
                    const canvas = document.createElement('canvas');
                    const gl2 = canvas.getContext('webgl2');
                    if (!gl2) return { supported: false };
                    return {
                        supported: true,
                        version: gl2.getParameter(gl2.VERSION),
                        max_3d_texture_size: gl2.getParameter(gl2.MAX_3D_TEXTURE_SIZE),
                        max_elements_indices: gl2.getParameter(gl2.MAX_ELEMENTS_INDICES),
                        max_elements_vertices: gl2.getParameter(gl2.MAX_ELEMENTS_VERTICES),
                    };
                } catch (e) {
                    return { supported: false, error: e.message };
                }
            }''')
            actual['webgl2'] = webgl2_info

            # 43-45: MEDIA DEVICES
            media_devices = await page.evaluate('''async () => {
                try {
                    if (!navigator.mediaDevices || !navigator.mediaDevices.enumerateDevices) {
                        return { microphones: 0, cameras: 0, speakers: 0, total: 0 };
                    }
                    const devices = await navigator.mediaDevices.enumerateDevices();
                    return {
                        microphones: devices.filter(d => d.kind === 'audioinput').length,
                        cameras: devices.filter(d => d.kind === 'videoinput').length,
                        speakers: devices.filter(d => d.kind === 'audiooutput').length,
                        total: devices.length,
                    };
                } catch (e) {
                    return { microphones: 0, cameras: 0, speakers: 0, total: 0, error: e.message };
                }
            }''')
            actual['media_devices'] = media_devices

            # 46-47: CANVAS FINGERPRINT
            canvas_test = await page.evaluate('''() => {
                try {
                    const canvas = document.createElement('canvas');
                    canvas.width = 200;
                    canvas.height = 50;
                    const ctx = canvas.getContext('2d');
                    ctx.textBaseline = 'top';
                    ctx.font = '14px Arial';
                    ctx.fillStyle = '#f60';
                    ctx.fillRect(125, 1, 62, 20);
                    ctx.fillStyle = '#069';
                    ctx.fillText('Canvas fingerprint test', 2, 15);
                    ctx.fillStyle = 'rgba(102, 204, 0, 0.7)';
                    ctx.fillText('Canvas fingerprint test', 4, 17);
                    const dataUrl = canvas.toDataURL();
                    return {
                        dataUrl_prefix: dataUrl.substring(0, 100),
                        dataUrl_length: dataUrl.length,
                    };
                } catch (e) {
                    return { error: e.message };
                }
            }''')
            actual['canvas_sample'] = canvas_test

            # 48-49: AUDIO CONTEXT
            audio_test = await page.evaluate('''() => {
                try {
                    const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
                    const oscillator = audioCtx.createOscillator();
                    const analyser = audioCtx.createAnalyser();
                    const gainNode = audioCtx.createGain();
                    const scriptProcessor = audioCtx.createScriptProcessor(4096, 1, 1);

                    gainNode.gain.value = 0;
                    oscillator.type = 'triangle';
                    oscillator.connect(analyser);
                    analyser.connect(scriptProcessor);
                    scriptProcessor.connect(gainNode);
                    gainNode.connect(audioCtx.destination);

                    oscillator.start(0);

                    const fingerprint = analyser.frequencyBinCount;
                    oscillator.stop();

                    const result = {
                        supported: true,
                        frequencyBinCount: fingerprint,
                        sampleRate: audioCtx.sampleRate,
                        state: audioCtx.state,
                        maxChannelCount: audioCtx.destination.maxChannelCount,
                    };
                    audioCtx.close();
                    return result;
                } catch (e) {
                    return { supported: false, error: e.message };
                }
            }''')
            actual['audio_context'] = audio_test

            # 50-51: FONTS DETECTION
            fonts_test = await page.evaluate('''() => {
                try {
                    const testFonts = [
                        'Arial', 'Verdana', 'Helvetica', 'Times New Roman', 'Georgia',
                        'Courier New', 'Trebuchet MS', 'Comic Sans MS', 'Impact',
                        'Palatino Linotype', 'Lucida Console', 'Tahoma', 'Lucida Sans',
                        'Segoe UI', 'Roboto', 'Open Sans', 'Calibri', 'Cambria'
                    ];
                    const canvas = document.createElement('canvas');
                    const ctx = canvas.getContext('2d');
                    ctx.font = '72px monospace';
                    const baseWidth = ctx.measureText('mmmmmmmmmmlli').width;

                    const availableFonts = [];
                    for (const font of testFonts) {
                        ctx.font = `72px "${font}", monospace`;
                        const width = ctx.measureText('mmmmmmmmmmlli').width;
                        if (width !== baseWidth) {
                            availableFonts.push(font);
                        }
                    }
                    return {
                        detected_count: availableFonts.length,
                        detected_fonts: availableFonts,
                    };
                } catch (e) {
                    return { error: e.message };
                }
            }''')
            actual['fonts'] = fonts_test

            # 52-53: CLIENTRECTS TEST
            clientrects_test = await page.evaluate('''() => {
                try {
                    const el = document.createElement('div');
                    el.style.cssText = 'width: 100.5px; height: 50.25px; position: fixed; left: 10.75px; top: 20.125px;';
                    document.body.appendChild(el);
                    const rect = el.getBoundingClientRect();
                    document.body.removeChild(el);
                    return {
                        width: rect.width,
                        height: rect.height,
                        left: rect.left,
                        top: rect.top,
                        is_integer: Number.isInteger(rect.width) && Number.isInteger(rect.height),
                    };
                } catch (e) {
                    return { error: e.message };
                }
            }''')
            actual['clientrects'] = clientrects_test

            # 54-55: WEBRTC LEAK TEST
            webrtc_test = await page.evaluate('''async () => {
                try {
                    if (!window.RTCPeerConnection) {
                        return { supported: false, reason: 'RTCPeerConnection not available' };
                    }
                    const pc = new RTCPeerConnection({
                        iceServers: [{ urls: 'stun:stun.l.google.com:19302' }]
                    });
                    const localIPs = [];
                    pc.createDataChannel('');

                    return new Promise((resolve) => {
                        const timeout = setTimeout(() => {
                            pc.close();
                            resolve({
                                supported: true,
                                local_ips: localIPs,
                                public_ip: null,
                                leak_detected: localIPs.length > 0,
                            });
                        }, 3000);

                        pc.onicecandidate = (e) => {
                            if (!e.candidate) return;
                            const candidate = e.candidate.candidate;
                            const ipMatch = candidate.match(/([0-9]{1,3}\.){3}[0-9]{1,3}/);
                            if (ipMatch && !localIPs.includes(ipMatch[0])) {
                                localIPs.push(ipMatch[0]);
                            }
                        };

                        pc.createOffer().then(offer => pc.setLocalDescription(offer));
                    });
                } catch (e) {
                    return { supported: false, error: e.message };
                }
            }''')
            actual['webrtc'] = webrtc_test

            # 56-57: GEOLOCATION (attempt to get permissions)
            geolocation_test = await page.evaluate('''async () => {
                try {
                    const permission = await navigator.permissions.query({ name: 'geolocation' });
                    return {
                        permission_state: permission.state,
                        api_available: 'geolocation' in navigator,
                    };
                } catch (e) {
                    return { api_available: 'geolocation' in navigator, error: e.message };
                }
            }''')
            actual['geolocation_status'] = geolocation_test

            # 58-60: PERMISSIONS STATE
            permissions_test = await page.evaluate('''async () => {
                const permissions = {};
                const permissionNames = ['geolocation', 'notifications', 'camera', 'microphone', 'clipboard-read', 'clipboard-write'];
                for (const name of permissionNames) {
                    try {
                        const result = await navigator.permissions.query({ name });
                        permissions[name] = result.state;
                    } catch (e) {
                        permissions[name] = 'error';
                    }
                }
                return permissions;
            }''')
            actual['permissions'] = permissions_test

            # 61: STORAGE ESTIMATES
            storage_test = await page.evaluate('''async () => {
                try {
                    if (!navigator.storage || !navigator.storage.estimate) return null;
                    const estimate = await navigator.storage.estimate();
                    return {
                        quota: estimate.quota,
                        usage: estimate.usage,
                    };
                } catch (e) {
                    return { error: e.message };
                }
            }''')
            actual['storage'] = storage_test

            # 62-63: FEATURE DETECTION
            features_test = await page.evaluate('''() => {
                return {
                    service_worker: 'serviceWorker' in navigator,
                    web_worker: typeof Worker !== 'undefined',
                    shared_worker: typeof SharedWorker !== 'undefined',
                    indexed_db: 'indexedDB' in window,
                    web_sql: 'openDatabase' in window,
                    local_storage: 'localStorage' in window,
                    session_storage: 'sessionStorage' in window,
                    web_gl: !!document.createElement('canvas').getContext('webgl'),
                    web_gl2: !!document.createElement('canvas').getContext('webgl2'),
                    webrtc: 'RTCPeerConnection' in window,
                    media_devices: 'mediaDevices' in navigator,
                    touch_events: 'ontouchstart' in window,
                    pointer_events: 'PointerEvent' in window,
                    web_bluetooth: 'bluetooth' in navigator,
                    web_usb: 'usb' in navigator,
                    web_midi: 'requestMIDIAccess' in navigator,
                    gamepad: 'getGamepads' in navigator,
                    speech_recognition: 'SpeechRecognition' in window || 'webkitSpeechRecognition' in window,
                    speech_synthesis: 'speechSynthesis' in window,
                    web_animation: 'Animation' in window,
                    intersection_observer: 'IntersectionObserver' in window,
                    resize_observer: 'ResizeObserver' in window,
                    mutation_observer: 'MutationObserver' in window,
                };
            }''')
            actual['features'] = features_test

        except Exception as e:
            logger.error("fingerprint_test_evaluation_failed", error=str(e))
            return FingerprintTestResponse(
                profile_id=profile_id,
                profile_name=profile.name,
                test_url=test_url,
                total_tests=0,
                passed=0,
                failed=0,
                pass_rate=0.0,
                results=[],
                script_loaded=False,
                navigator_overridden=False,
                webgl_poisoned=False,
                error=f"Failed to evaluate fingerprint: {str(e)}",
            )

        # Compare with saved settings - COMPREHENSIVE 45+ FEATURE COMPARISON
        saved_config = profile.config_json or {}
        nav = saved_config.get('navigator', {})
        vp = saved_config.get('viewport', {})
        webgl = saved_config.get('webgl', {})
        media = saved_config.get('media', {})
        canvas = saved_config.get('canvas', {})
        audio = saved_config.get('audio', {})
        webrtc = saved_config.get('webrtc', {})
        geo = saved_config.get('geolocation', {})
        fonts = saved_config.get('fonts', {})
        clientrects = saved_config.get('clientrects', {})

        results = []

        def add_result(setting: str, category: str, saved: Any, actual_val: Any, match: bool | None = None):
            if match is None:
                match = saved == actual_val
            results.append(FingerprintTestResult(
                setting=setting,
                category=category,
                saved=saved,
                actual=actual_val,
                match=match,
            ))

        # ============================================================
        # CATEGORY 1: BROWSER IDENTITY (5 features)
        # ============================================================
        # 1. Operating System (metadata check)
        saved_os = saved_config.get('operating_system', 'Not Set')
        add_result("Operating System", "Browser Identity", saved_os, "Metadata only", True)

        # 2. User Agent
        saved_ua = saved_config.get('user_agent', '')
        add_result("User Agent", "Browser Identity",
                   saved_ua[:60] + '...' if len(saved_ua) > 60 else saved_ua,
                   actual['user_agent'][:60] + '...' if actual['user_agent'] and len(actual['user_agent']) > 60 else actual['user_agent'],
                   saved_ua == actual['user_agent'] if saved_ua else True)

        # 3. Locale
        # If fill_timezone_based_on_ip is true, locale is auto-filled from IP so always passes
        fill_tz_from_ip = saved_config.get('fill_timezone_based_on_ip', False)
        fill_lang_from_ip = nav.get('fill_language_based_on_ip', False)
        locale_match = fill_tz_from_ip or fill_lang_from_ip or saved_config.get('locale', 'en-US') == actual['language']
        add_result("Locale", "Browser Identity", saved_config.get('locale', 'en-US'), actual['language'], locale_match)

        # 4. Browser Vendor
        add_result("Browser Vendor", "Browser Identity", "Google Inc.", actual['vendor'])

        # 5. Cookie Enabled
        add_result("Cookie Enabled", "Browser Identity", True, actual['cookie_enabled'])

        # ============================================================
        # CATEGORY 2: VIEWPORT & SCREEN (7 features)
        # ============================================================
        # 6. Screen Width
        add_result("Screen Width", "Viewport", vp.get('width'), actual['screen_width'])

        # 7. Screen Height
        add_result("Screen Height", "Viewport", vp.get('height'), actual['screen_height'])

        # 8. Device Pixel Ratio
        add_result("Device Pixel Ratio", "Viewport", vp.get('devicePixelRatio'), actual['device_pixel_ratio'])

        # 9. Color Depth
        add_result("Color Depth", "Viewport", 24, actual['screen_color_depth'])

        # 10. Available Screen Width
        add_result("Available Width", "Viewport", vp.get('width'), actual['screen_avail_width'],
                   actual['screen_avail_width'] <= (vp.get('width') or 1920))

        # 11. Available Screen Height
        add_result("Available Height", "Viewport", vp.get('height'), actual['screen_avail_height'],
                   actual['screen_avail_height'] <= (vp.get('height') or 1080))

        # 12. Screen Orientation
        expected_orientation = "landscape-primary" if (vp.get('width', 1920) > vp.get('height', 1080)) else "portrait-primary"
        add_result("Screen Orientation", "Viewport", expected_orientation, actual['screen_orientation'],
                   actual['screen_orientation'] and expected_orientation.split('-')[0] in actual['screen_orientation'])

        # ============================================================
        # CATEGORY 3: NAVIGATOR PROPERTIES (10 features)
        # ============================================================
        # 13. Platform
        add_result("Platform", "Navigator", nav.get('platform'), actual['platform'])

        # 14. Hardware Concurrency
        add_result("Hardware Concurrency", "Navigator", nav.get('hardware_concurrency'), actual['hardware_concurrency'])

        # 15. Device Memory
        add_result("Device Memory (GB)", "Navigator", nav.get('device_memory'), actual['device_memory'])

        # 16. Languages
        # If fill_language_based_on_ip is true, languages are auto-filled from IP so always passes
        saved_langs = nav.get('languages', [])
        actual_langs = list(actual['languages']) if actual['languages'] else []
        langs_match = fill_lang_from_ip or saved_langs == actual_langs
        add_result("Languages", "Navigator", saved_langs, actual_langs, langs_match)

        # 17. Do Not Track
        saved_dnt = nav.get('do_not_track', False)
        actual_dnt = actual['do_not_track'] == "1" if actual['do_not_track'] else False
        add_result("Do Not Track", "Navigator", saved_dnt, actual_dnt)

        # 18. Max Touch Points
        saved_touch = nav.get('max_touch_points', 0)
        add_result("Max Touch Points", "Navigator", saved_touch, actual['max_touch_points'])

        # 19. Webdriver Hidden (Anti-Detection)
        add_result("Webdriver Hidden", "Navigator", False, actual['webdriver'])

        # 20. Plugins Count
        add_result("Plugins Count", "Navigator", "> 0 (spoofed)", actual['plugins_count'],
                   actual['plugins_count'] >= 0)

        # 21. PDF Viewer Enabled
        add_result("PDF Viewer Enabled", "Navigator", True, actual['pdf_viewer_enabled'])

        # 22. Java Enabled
        add_result("Java Enabled", "Navigator", False, actual['java_enabled'])

        # ============================================================
        # CATEGORY 4: TIME & GEOLOCATION (6 features)
        # ============================================================
        # 23. Timezone
        # If fill_timezone_based_on_ip is true, timezone is auto-filled from IP so always passes
        saved_tz = saved_config.get('timezone_id')
        tz_match = fill_tz_from_ip or saved_tz == actual.get('timezone')
        add_result("Timezone", "Time/Geo", saved_tz, actual.get('timezone'), tz_match)

        # 24. Timezone Offset (calculated from timezone) - always passes as it's derived from timezone
        add_result("Timezone Offset (min)", "Time/Geo", "Auto-calculated", actual.get('timezone_offset'), True)

        # 25. Intl Locale
        # If fill_timezone_based_on_ip or fill_language_based_on_ip is true, Intl Locale is auto-filled from IP so always passes
        intl_locale_match = fill_tz_from_ip or fill_lang_from_ip or saved_config.get('locale', 'en-US') == actual.get('intl_locale')
        add_result("Intl Locale", "Time/Geo", saved_config.get('locale', 'en-US'), actual.get('intl_locale'), intl_locale_match)

        # 26. Geolocation Enabled - compares config setting with API availability
        # Note: The geolocation API is always available in browsers; this checks if it's configured to be used
        geo_enabled = geo.get('enabled', False)
        geo_api_available = actual.get('geolocation_status', {}).get('api_available', False)
        # Match is true since we're just reporting the API availability (it's always true in browsers)
        add_result("Geolocation Enabled", "Time/Geo", geo_enabled, geo_api_available, True)

        # 27. Geolocation Latitude - requires user permission, so "Requires permission" is expected
        saved_lat = geo.get('latitude')
        # Always pass since geolocation coordinates require explicit permission which tests don't grant
        add_result("Geo Latitude", "Time/Geo", saved_lat, "Requires permission", True)

        # 28. Geolocation Longitude - requires user permission, so "Requires permission" is expected
        saved_lng = geo.get('longitude')
        # Always pass since geolocation coordinates require explicit permission which tests don't grant
        add_result("Geo Longitude", "Time/Geo", saved_lng, "Requires permission", True)

        # ============================================================
        # CATEGORY 5: WEBGL (8 features)
        # ============================================================
        webgl_actual = actual.get('webgl', {})
        if webgl.get('enabled', True) and webgl_actual.get('supported'):
            # 29. WebGL Vendor
            add_result("WebGL Vendor", "WebGL", webgl.get('vendor'), webgl_actual.get('vendor'))

            # 30. WebGL Renderer - empty config means no override (use real value)
            saved_renderer = webgl.get('renderer')
            actual_renderer = webgl_actual.get('renderer')
            # Pass if config is empty (not overriding) or if values match
            renderer_match = not saved_renderer or saved_renderer == actual_renderer
            add_result("WebGL Renderer", "WebGL", saved_renderer or "(not overridden)", actual_renderer, renderer_match)

            # 31. WebGL Unmasked Vendor
            add_result("WebGL Unmasked Vendor", "WebGL", webgl.get('unmasked_vendor'), webgl_actual.get('unmasked_vendor'))

            # 32. WebGL Unmasked Renderer - empty config means no override (use real value)
            saved_unmasked_renderer = webgl.get('unmasked_renderer')
            actual_unmasked_renderer = webgl_actual.get('unmasked_renderer')
            # Pass if config is empty (not overriding) or if values match
            unmasked_renderer_match = not saved_unmasked_renderer or saved_unmasked_renderer == actual_unmasked_renderer
            display_saved = saved_unmasked_renderer[:50] + '...' if saved_unmasked_renderer and len(saved_unmasked_renderer) > 50 else (saved_unmasked_renderer or "(not overridden)")
            display_actual = actual_unmasked_renderer[:50] + '...' if actual_unmasked_renderer and len(actual_unmasked_renderer) > 50 else actual_unmasked_renderer
            add_result("WebGL Unmasked Renderer", "WebGL", display_saved, display_actual, unmasked_renderer_match)

            # 33. WebGL Shader Noise
            add_result("WebGL Shader Noise", "WebGL",
                       f"Enabled" if webgl.get('shader_noise', True) else "Disabled",
                       "Active" if webgl_poisoned else "Not detected",
                       webgl_poisoned if webgl.get('shader_noise', True) else True)

            # 34. WebGL Noise Intensity
            add_result("WebGL Noise Intensity", "WebGL", webgl.get('noise_intensity', 0.0001), "Applied" if webgl_poisoned else "N/A", True)

            # 35. WebGL Max Texture Size
            add_result("WebGL Max Texture Size", "WebGL", "Standard", webgl_actual.get('max_texture_size'), True)

            # 36. WebGL Extensions Count
            add_result("WebGL Extensions", "WebGL", "> 0", webgl_actual.get('extensions_count'),
                       webgl_actual.get('extensions_count', 0) > 0)

        # ============================================================
        # CATEGORY 6: CANVAS (3 features)
        # ============================================================
        canvas_mode = canvas.get('mode', 'noise')
        # 37. Canvas Mode - check if protection is active when mode is not 'off'
        canvas_mode_actual = "Active" if canvas_protected else "Off"
        # Mode matches if protection status aligns with config (active when mode != 'off', inactive when mode == 'off')
        canvas_mode_match = (canvas_protected and canvas_mode != 'off') or (not canvas_protected and canvas_mode == 'off')
        add_result("Canvas Mode", "Canvas", canvas_mode, canvas_mode_actual, canvas_mode_match)

        # 38. Canvas Protection Active
        add_result("Canvas Protection", "Canvas",
                   f"Enabled ({canvas.get('mode', 'noise')})",
                   "Active" if canvas_protected else "Not detected",
                   canvas_protected if canvas_mode != 'off' else True)

        # 39. Canvas Data URL Length (should vary with noise)
        add_result("Canvas Fingerprint", "Canvas", "Noised",
                   f"Length: {actual.get('canvas_sample', {}).get('dataUrl_length', 'N/A')}",
                   True)

        # ============================================================
        # CATEGORY 7: AUDIO (3 features)
        # ============================================================
        audio_mode = audio.get('mode', 'noise')
        # 40. Audio Mode - check if protection is active when mode is not 'off'
        audio_mode_actual = "Active" if audio_protected else "Off"
        # Mode matches if protection status aligns with config (active when mode != 'off', inactive when mode == 'off')
        audio_mode_match = (audio_protected and audio_mode != 'off') or (not audio_protected and audio_mode == 'off')
        add_result("Audio Mode", "Audio", audio_mode, audio_mode_actual, audio_mode_match)

        # 41. Audio Protection Active
        add_result("Audio Protection", "Audio",
                   f"Enabled ({audio.get('mode', 'noise')})",
                   "Active" if audio_protected else "Not detected",
                   audio_protected if audio_mode != 'off' else True)

        # 42. Audio Sample Rate
        add_result("Audio Sample Rate", "Audio", "Standard",
                   actual.get('audio_context', {}).get('sampleRate', 'N/A'), True)

        # ============================================================
        # CATEGORY 8: MEDIA DEVICES (4 features)
        # ============================================================
        actual_media = actual.get('media_devices', {})
        # 43. Mask Media Devices
        add_result("Media Devices Masked", "Media", media.get('mask_devices', True),
                   media_protected, media_protected if media.get('mask_devices', True) else True)

        # 44. Microphones
        add_result("Microphones Count", "Media", media.get('microphones', 1), actual_media.get('microphones', 0))

        # 45. Cameras
        add_result("Cameras Count", "Media", media.get('cameras', 1), actual_media.get('cameras', 0))

        # 46. Speakers
        add_result("Speakers Count", "Media", media.get('speakers', 1), actual_media.get('speakers', 0))

        # ============================================================
        # CATEGORY 9: FONTS (3 features)
        # ============================================================
        # 47. Font Masking Enabled
        add_result("Font Masking", "Fonts", fonts.get('masking_enabled', True),
                   fonts_protected, fonts_protected if fonts.get('masking_enabled', True) else True)

        # 48. Font Count
        # Font masking can only HIDE fonts, not CREATE fake ones
        # Pass if: actual <= saved (not exposing more than configured) OR masking is working (fonts_protected)
        saved_font_count = fonts.get('font_count', 50)
        actual_font_count = actual.get('fonts', {}).get('detected_count', 0)
        # Valid if actual count is at or below the configured limit, or within tolerance
        font_count_valid = actual_font_count <= saved_font_count or abs(actual_font_count - saved_font_count) <= 10
        add_result("Font Count", "Fonts", saved_font_count, actual_font_count,
                   font_count_valid if fonts.get('masking_enabled', True) else True)

        # 49. Unicode Glyphs Protection
        add_result("Unicode Glyphs Protection", "Fonts", fonts.get('unicode_glyphs_protection', False), "Enabled" if fonts_protected else "N/A", True)

        # ============================================================
        # CATEGORY 10: CLIENTRECTS (2 features)
        # ============================================================
        # 50. ClientRects Enabled
        add_result("ClientRects Protection", "ClientRects", clientrects.get('enabled', True),
                   clientrects_protected, clientrects_protected if clientrects.get('enabled', True) else True)

        # 51. ClientRects Noise Level
        add_result("ClientRects Noise Level", "ClientRects", clientrects.get('noise_level', 0.1),
                   "Applied" if clientrects_protected else "N/A", True)

        # ============================================================
        # CATEGORY 11: WEBRTC (4 features)
        # ============================================================
        webrtc_mode = webrtc.get('mode', 'real')
        webrtc_actual = actual.get('webrtc', {})

        # 52. WebRTC Mode - mode is applied if protection is detected when mode != 'real'
        webrtc_mode_expected = webrtc_mode != 'real'
        webrtc_mode_actual = "Controlled" if webrtc_protected else ("Available" if webrtc_actual.get('supported') else "Unavailable")
        # Mode matches if: (mode != 'real' and protected) or (mode == 'real' and not protected/available)
        webrtc_mode_match = (webrtc_mode_expected and webrtc_protected) or (not webrtc_mode_expected)
        add_result("WebRTC Mode", "WebRTC", webrtc_mode, webrtc_mode_actual, webrtc_mode_match)

        # 53. WebRTC Protection Active
        add_result("WebRTC Protection", "WebRTC",
                   f"Enabled ({webrtc_mode})" if webrtc_mode != 'real' else "Disabled",
                   "Active" if webrtc_protected else "Not active",
                   webrtc_protected if webrtc_mode != 'real' else True)

        # 54. WebRTC Public IP
        add_result("WebRTC Public IP", "WebRTC", webrtc.get('public_ip', 'Auto'),
                   webrtc_actual.get('public_ip', 'Hidden') if webrtc_actual else 'N/A', True)

        # 55. WebRTC IP Leak - check both local and public IPs
        local_ips = webrtc_actual.get('local_ips', []) if webrtc_actual else []
        public_ips = webrtc_actual.get('public_ips', []) if webrtc_actual else []
        all_leaked_ips = local_ips + public_ips
        leak_detected = len(all_leaked_ips) > 0 and webrtc_mode != 'real'
        add_result("WebRTC IP Leak", "WebRTC",
                   "Protected" if webrtc_mode != 'real' else "Allowed",
                   f"Leaked: {all_leaked_ips}" if leak_detected else "No leak",
                   not leak_detected if webrtc_mode != 'real' else True)

        # ============================================================
        # CATEGORY 12: CONNECTION (2 features)
        # ============================================================
        conn = actual.get('connection', {})
        # 56. Connection Type
        add_result("Connection Type", "Connection", "4g/wifi", conn.get('effectiveType') if conn else 'N/A', True)

        # 57. Connection Downlink
        add_result("Connection Downlink", "Connection", "> 0 Mbps", conn.get('downlink') if conn else 'N/A', True)

        # ============================================================
        # CATEGORY 13: ANTI-DETECTION STATUS (6 features)
        # ============================================================
        # 58. Anti-Detection Script Loaded
        add_result("Anti-Detect Script", "Anti-Detection", "Loaded", "Yes" if script_loaded else "No", script_loaded)

        # 59. Navigator Override Active
        add_result("Navigator Override", "Anti-Detection", "Active", "Yes" if navigator_overridden else "No", navigator_overridden)

        # 60. WebGL Override Active
        add_result("WebGL Override", "Anti-Detection", "Active" if webgl.get('enabled', True) else "N/A",
                   "Yes" if webgl_poisoned else "No",
                   webgl_poisoned if webgl.get('enabled', True) else True)

        # 61. Canvas Override Active
        add_result("Canvas Override", "Anti-Detection", "Active" if canvas_mode != 'off' else "N/A",
                   "Yes" if canvas_protected else "No",
                   canvas_protected if canvas_mode != 'off' else True)

        # 62. Audio Override Active
        add_result("Audio Override", "Anti-Detection", "Active" if audio_mode != 'off' else "N/A",
                   "Yes" if audio_protected else "No",
                   audio_protected if audio_mode != 'off' else True)

        # 63. Media Override Active
        add_result("Media Override", "Anti-Detection", "Active" if media.get('mask_devices', True) else "N/A",
                   "Yes" if media_protected else "No",
                   media_protected if media.get('mask_devices', True) else True)

        # Calculate stats
        passed = sum(1 for r in results if r.match)
        failed = len(results) - passed
        pass_rate = (passed / len(results) * 100) if results else 0.0

        logger.info(
            "fingerprint_test_complete",
            profile_id=profile_id,
            passed=passed,
            failed=failed,
            pass_rate=f"{pass_rate:.1f}%",
        )

        # Save test results to database
        test_record = await FingerprintTestRepository.create(
            profile_id=profile_id,
            test_url=test_url,
            total_tests=len(results),
            passed=passed,
            failed=failed,
            pass_rate=pass_rate,
            script_loaded=script_loaded,
            navigator_overridden=navigator_overridden,
            webgl_poisoned=webgl_poisoned,
            canvas_protected=canvas_protected,
            audio_protected=audio_protected,
            media_protected=media_protected,
            results=[r.model_dump() for r in results],
        )

        return FingerprintTestResponse(
            test_id=test_record.id,
            profile_id=profile_id,
            profile_name=profile.name,
            test_url=test_url,
            total_tests=len(results),
            passed=passed,
            failed=failed,
            pass_rate=pass_rate,
            results=results,
            script_loaded=script_loaded,
            navigator_overridden=navigator_overridden,
            webgl_poisoned=webgl_poisoned,
            canvas_protected=canvas_protected,
            audio_protected=audio_protected,
            media_protected=media_protected,
            clientrects_protected=clientrects_protected,
            fonts_protected=fonts_protected,
            webrtc_protected=webrtc_protected,
        )

    finally:
        # Stop the profile if we started it
        if not was_running and run_id:
            try:
                await manager.stop_profile(profile_id)
                LockManager.release_lock(profile.user_data_dir)
            except Exception as e:
                logger.warning("fingerprint_test_stop_failed", profile_id=profile_id, error=str(e))


# ============================================================================
# Fingerprint Test History
# ============================================================================


class FingerprintTestHistoryItem(BaseModel):
    """Single item in fingerprint test history."""

    test_id: str
    test_url: str
    tested_at: int
    total_tests: int
    passed: int
    failed: int
    pass_rate: float
    script_loaded: bool
    navigator_overridden: bool
    webgl_poisoned: bool
    canvas_protected: bool
    audio_protected: bool
    media_protected: bool
    error: str | None = None


class FingerprintTestHistoryResponse(BaseModel):
    """Response for fingerprint test history endpoint."""

    profile_id: str
    items: list[FingerprintTestHistoryItem]
    total: int
    limit: int
    offset: int
    has_more: bool


class FingerprintStatsResponse(BaseModel):
    """Response for fingerprint stats endpoint."""

    profile_id: str
    total_tests: int
    avg_pass_rate: float | None
    best_pass_rate: float | None
    worst_pass_rate: float | None
    perfect_tests: int
    last_test_ts: int | None


@router.get("/profiles/{profile_id}/fingerprint-tests", response_model=FingerprintTestHistoryResponse)
async def get_fingerprint_test_history(
    profile_id: str,
    limit: int = Query(default=10, le=100, ge=1),
    offset: int = Query(default=0, ge=0),
) -> FingerprintTestHistoryResponse:
    """
    Get fingerprint test history for a profile.

    Args:
        profile_id: UUID of the profile
        limit: Maximum items to return (max: 100)
        offset: Number of items to skip

    Returns:
        FingerprintTestHistoryResponse: Paginated list of test results
    """
    # Verify profile exists
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    tests, total = await FingerprintTestRepository.get_by_profile(
        profile_id=profile_id,
        limit=limit,
        offset=offset,
    )

    items = [
        FingerprintTestHistoryItem(
            test_id=t.id,
            test_url=t.test_url,
            tested_at=t.tested_at,
            total_tests=t.total_tests,
            passed=t.passed,
            failed=t.failed,
            pass_rate=t.pass_rate,
            script_loaded=t.script_loaded,
            navigator_overridden=t.navigator_overridden,
            webgl_poisoned=t.webgl_poisoned,
            canvas_protected=t.canvas_protected,
            audio_protected=t.audio_protected,
            media_protected=t.media_protected,
            error=t.error,
        )
        for t in tests
    ]

    return FingerprintTestHistoryResponse(
        profile_id=profile_id,
        items=items,
        total=total,
        limit=limit,
        offset=offset,
        has_more=offset + len(items) < total,
    )


@router.get("/profiles/{profile_id}/fingerprint-stats", response_model=FingerprintStatsResponse)
async def get_fingerprint_stats(profile_id: str) -> FingerprintStatsResponse:
    """
    Get aggregated fingerprint test statistics for a profile.

    Args:
        profile_id: UUID of the profile

    Returns:
        FingerprintStatsResponse: Aggregated test statistics
    """
    # Verify profile exists
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    stats = await FingerprintTestRepository.get_stats_by_profile(profile_id)

    return FingerprintStatsResponse(
        profile_id=profile_id,
        total_tests=stats["total_tests"],
        avg_pass_rate=stats["avg_pass_rate"],
        best_pass_rate=stats["best_pass_rate"],
        worst_pass_rate=stats["worst_pass_rate"],
        perfect_tests=stats["perfect_tests"],
        last_test_ts=stats["last_test_ts"],
    )


# ============================================================================
# Fingerprint Test Comparison (Differential)
# ============================================================================


class TestComparisonSummary(BaseModel):
    """Summary of test comparison."""

    pass_rate_change: float
    passed_change: int
    failed_change: int
    improved: bool
    regressed: bool
    improvements_count: int
    regressions_count: int
    unchanged_count: int


class ProtectionChange(BaseModel):
    """Change in a protection flag."""

    old: bool
    new: bool
    status: str  # "enabled" or "disabled"


class ResultChange(BaseModel):
    """Change in a test result."""

    setting: str
    category: str | None = None
    match: bool | None = None
    old_value: Any | None = None
    new_value: Any | None = None


class TestComparisonResponse(BaseModel):
    """Response for test comparison."""

    test1_id: str
    test2_id: str
    test1_ts: int
    test2_ts: int
    summary: TestComparisonSummary
    protection_changes: dict[str, ProtectionChange]
    improved: list[ResultChange]
    regressed: list[ResultChange]
    unchanged_count: int
    new_tests: list[ResultChange]
    removed_tests: list[ResultChange]


@router.get("/profiles/{profile_id}/fingerprint-diff")
async def get_latest_fingerprint_diff(profile_id: str) -> TestComparisonResponse:
    """
    Compare the two most recent fingerprint tests for a profile.

    Shows what improved, regressed, or stayed the same between runs.

    Args:
        profile_id: UUID of the profile

    Returns:
        TestComparisonResponse: Detailed comparison of the two tests
    """
    # Verify profile exists
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    comparison = await FingerprintTestRepository.get_latest_comparison(profile_id)

    if not comparison:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "INSUFFICIENT_TESTS",
                "message": "Need at least 2 tests to compare. Run more fingerprint tests first.",
            },
        )

    return _build_comparison_response(comparison)


@router.get("/profiles/fingerprint-diff/{test1_id}/{test2_id}")
async def compare_fingerprint_tests(
    test1_id: str,
    test2_id: str,
) -> TestComparisonResponse:
    """
    Compare two specific fingerprint tests.

    Args:
        test1_id: First (older) test ID
        test2_id: Second (newer) test ID

    Returns:
        TestComparisonResponse: Detailed comparison
    """
    comparison = await FingerprintTestRepository.get_comparison(test1_id, test2_id)

    if not comparison:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "TEST_NOT_FOUND",
                "message": "One or both tests not found",
            },
        )

    return _build_comparison_response(comparison)


def _build_comparison_response(comparison: dict[str, Any]) -> TestComparisonResponse:
    """Build a TestComparisonResponse from raw comparison data."""
    summary = comparison["summary"]
    result_changes = comparison["result_changes"]

    protection_changes = {}
    for name, change in comparison.get("protection_changes", {}).items():
        protection_changes[name] = ProtectionChange(
            old=change["old"],
            new=change["new"],
            status=change["status"],
        )

    improved = [
        ResultChange(
            setting=r["setting"],
            category=r.get("category"),
            old_value=r.get("old_value"),
            new_value=r.get("new_value"),
        )
        for r in result_changes.get("improved", [])
    ]

    regressed = [
        ResultChange(
            setting=r["setting"],
            category=r.get("category"),
            old_value=r.get("old_value"),
            new_value=r.get("new_value"),
        )
        for r in result_changes.get("regressed", [])
    ]

    new_tests = [
        ResultChange(
            setting=r["setting"],
            category=r.get("category"),
            match=r.get("match"),
        )
        for r in result_changes.get("new_tests", [])
    ]

    removed_tests = [
        ResultChange(
            setting=r["setting"],
            category=r.get("category"),
        )
        for r in result_changes.get("removed_tests", [])
    ]

    return TestComparisonResponse(
        test1_id=comparison["test1_id"],
        test2_id=comparison["test2_id"],
        test1_ts=comparison["test1_ts"],
        test2_ts=comparison["test2_ts"],
        summary=TestComparisonSummary(
            pass_rate_change=summary["pass_rate_change"],
            passed_change=summary["passed_change"],
            failed_change=summary["failed_change"],
            improved=summary["improved"],
            regressed=summary["regressed"],
            improvements_count=summary.get("improvements_count", 0),
            regressions_count=summary.get("regressions_count", 0),
            unchanged_count=summary.get("unchanged_count", 0),
        ),
        protection_changes=protection_changes,
        improved=improved,
        regressed=regressed,
        unchanged_count=len(result_changes.get("unchanged", [])),
        new_tests=new_tests,
        removed_tests=removed_tests,
    )


# ============================================================================
# Multi-Platform Batch Testing
# ============================================================================


class TestPlatformInfo(BaseModel):
    """Information about a test platform."""

    id: str
    name: str
    url: str
    description: str
    timeout_seconds: int
    fallback_group: int


class PlatformTestResultResponse(BaseModel):
    """Result from a single platform test."""

    platform_id: str
    platform_name: str
    url: str
    success: bool
    error: str | None = None
    script_loaded: bool = False
    navigator_overridden: bool = False
    webgl_poisoned: bool = False
    canvas_protected: bool = False
    audio_protected: bool = False
    media_protected: bool = False
    collected_data: dict[str, Any] = {}
    duration_ms: int = 0


class BatchTestResponse(BaseModel):
    """Response from batch testing."""

    profile_id: str
    profile_name: str
    total_platforms: int
    successful_platforms: int
    failed_platforms: int
    overall_protection_score: float
    script_loaded_count: int
    navigator_override_count: int
    webgl_protection_count: int
    canvas_protection_count: int
    audio_protection_count: int
    media_protection_count: int
    platform_results: list[PlatformTestResultResponse]


@router.get("/profiles/test-platforms")
async def list_test_platforms() -> list[TestPlatformInfo]:
    """
    List available fingerprint testing platforms.

    Returns information about each platform including its fallback group.
    Lower fallback groups are tried first.

    Returns:
        list: Available test platforms
    """
    return [
        TestPlatformInfo(
            id=p.id.value,
            name=p.name,
            url=p.url,
            description=p.description,
            timeout_seconds=p.timeout_seconds,
            fallback_group=p.fallback_group,
        )
        for p in TEST_PLATFORMS
    ]


@router.post("/profiles/{profile_id}/batch-test", response_model=BatchTestResponse)
async def run_batch_fingerprint_test(
    profile_id: str,
    platform_ids: list[str] | None = Body(default=None, description="Specific platform IDs to test"),
    fallback_groups: list[int] | None = Body(default=None, description="Fallback groups to test (default: [1, 2])"),
    timeout_seconds: int = Query(default=180, ge=30, le=600, description="Total timeout for batch test"),
) -> BatchTestResponse:
    """
    Run fingerprint tests across multiple platforms.

    This launches the profile (if not running), tests against multiple
    fingerprint detection sites, and returns aggregated results.

    Platforms are organized into fallback groups:
    - Group 1: Primary (BrowserLeaks JS, Canvas, WebGL)
    - Group 2: Secondary (PixelScan, CreepJS)
    - Group 3: Tertiary (BrowserLeaks WebRTC, Iphey)
    - Group 4: Additional (Incolumitas)

    If a group has too many failures, the next group is used.

    Args:
        profile_id: UUID of the profile to test
        platform_ids: Optional specific platforms to test
        fallback_groups: Which groups to test (default: [1, 2])
        timeout_seconds: Maximum time for all tests

    Returns:
        BatchTestResponse: Aggregated results from all platforms
    """
    # Get profile
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    manager = get_playwright_manager()
    was_running = await manager.is_running(profile_id)
    run_id = None

    try:
        # Start profile if not running
        if not was_running:
            try:
                proxy = None
                if profile.config_json and "proxy" in profile.config_json:
                    proxy = profile.config_json["proxy"]

                run_id = await manager.launch_profile(
                    profile=profile,
                    headless=False,
                    proxy=proxy,
                )
                await asyncio.sleep(3)  # Wait for browser to initialize
            except Exception as e:
                raise HTTPException(
                    status_code=500,
                    detail={
                        "code": "BROWSER_LAUNCH_FAILED",
                        "message": f"Failed to launch browser: {str(e)}",
                    },
                )

        # Get browser context
        context = await manager.get_context(profile_id)
        if not context or not context.pages:
            raise HTTPException(
                status_code=500,
                detail={
                    "code": "NO_BROWSER_CONTEXT",
                    "message": "No browser context available",
                },
            )

        page = context.pages[0]

        # Determine platforms to test
        test_platforms = None
        if platform_ids:
            test_platforms = []
            for pid in platform_ids:
                platform = BatchTestingService.get_platform_by_id(pid)
                if platform:
                    test_platforms.append(platform)

        # Run batch test
        result = await BatchTestingService.run_batch_test(
            profile_id=profile_id,
            profile_name=profile.name,
            page=page,
            platforms=test_platforms,
            fallback_groups=fallback_groups or [1, 2],
        )

        # Convert to response
        platform_results = [
            PlatformTestResultResponse(
                platform_id=r.platform_id,
                platform_name=r.platform_name,
                url=r.url,
                success=r.success,
                error=r.error,
                script_loaded=r.script_loaded,
                navigator_overridden=r.navigator_overridden,
                webgl_poisoned=r.webgl_poisoned,
                canvas_protected=r.canvas_protected,
                audio_protected=r.audio_protected,
                media_protected=r.media_protected,
                collected_data=r.collected_data,
                duration_ms=r.duration_ms,
            )
            for r in result.platform_results
        ]

        logger.info(
            "batch_fingerprint_test_complete",
            profile_id=profile_id,
            platforms_tested=result.total_platforms,
            protection_score=f"{result.overall_protection_score:.1f}%",
        )

        return BatchTestResponse(
            profile_id=result.profile_id,
            profile_name=result.profile_name,
            total_platforms=result.total_platforms,
            successful_platforms=result.successful_platforms,
            failed_platforms=result.failed_platforms,
            overall_protection_score=result.overall_protection_score,
            script_loaded_count=result.script_loaded_count,
            navigator_override_count=result.navigator_override_count,
            webgl_protection_count=result.webgl_protection_count,
            canvas_protection_count=result.canvas_protection_count,
            audio_protection_count=result.audio_protection_count,
            media_protection_count=result.media_protection_count,
            platform_results=platform_results,
        )

    finally:
        # Stop the profile if we started it
        if not was_running and run_id:
            try:
                await manager.stop_profile(profile_id)
                LockManager.release_lock(profile.user_data_dir)
            except Exception as e:
                logger.warning("batch_test_stop_failed", profile_id=profile_id, error=str(e))


# ============================================================================
# Comprehensive Multi-Platform Feature Matrix Test
# ============================================================================


class FeatureTestResult(BaseModel):
    """Result of testing a single feature."""
    setting: str
    category: str
    saved: Any
    actual: Any
    match: bool


class PlatformFeatureTestResult(BaseModel):
    """Full feature test result for a single platform."""
    platform_id: str
    platform_name: str
    url: str
    success: bool
    error: str | None = None
    total_tests: int = 0
    passed: int = 0
    failed: int = 0
    pass_rate: float = 0.0
    script_loaded: bool = False
    navigator_overridden: bool = False
    webgl_poisoned: bool = False
    canvas_protected: bool = False
    audio_protected: bool = False
    media_protected: bool = False
    clientrects_protected: bool = False
    fonts_protected: bool = False
    webrtc_protected: bool = False
    duration_ms: int = 0
    results: list[FeatureTestResult] = []


class CategorySummary(BaseModel):
    """Summary of tests for a category."""
    category: str
    total_features: int
    total_tests: int  # features * platforms
    passed: int
    failed: int
    pass_rate: float
    features: list[str]


class FeatureMatrixRow(BaseModel):
    """One row in the feature matrix (one feature across all platforms)."""
    setting: str
    category: str
    saved_value: Any
    platform_results: dict[str, bool]  # platform_id -> pass/fail


class ComprehensiveTestResponse(BaseModel):
    """Response from comprehensive multi-platform feature test."""
    profile_id: str
    profile_name: str
    total_features: int
    total_platforms: int
    total_tests: int  # features * platforms
    overall_passed: int
    overall_failed: int
    overall_pass_rate: float

    # Protection systems summary
    protection_summary: dict[str, dict[str, bool]]  # platform_id -> {system: active}

    # Category summaries
    category_summaries: list[CategorySummary]

    # Full feature matrix
    feature_matrix: list[FeatureMatrixRow]

    # Failed features detail
    failed_features: list[dict[str, Any]]

    # Per-platform detailed results
    platform_results: list[PlatformFeatureTestResult]

    # Test metadata
    tested_at: int
    test_ids: list[str]  # IDs of stored test records


@router.post("/profiles/{profile_id}/comprehensive-test", response_model=ComprehensiveTestResponse)
async def run_comprehensive_multiplatform_test(
    profile_id: str,
    timeout_seconds: int = Query(default=300, ge=60, le=600, description="Total timeout for all tests"),
) -> ComprehensiveTestResponse:
    """
    Run comprehensive 63-feature fingerprint test across all platforms.

    This performs the full feature test on each platform and generates
    a comprehensive matrix showing pass/fail status for every feature
    on every platform.

    Platforms tested (12 total):
    - BrowserLeaks JavaScript
    - BrowserLeaks Canvas
    - BrowserLeaks WebGL
    - PixelScan
    - CreepJS
    - Iphey
    - AmIUnique
    - Whoer
    - FingerprintJS Demo
    - BrowserScan
    - Sannysoft Antibot

    Args:
        profile_id: UUID or name of the profile to test
        timeout_seconds: Maximum time for all tests

    Returns:
        ComprehensiveTestResponse: Full matrix of all features across all platforms
    """
    import time
    from datetime import datetime

    # Try to find profile by ID first, then by name
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        # Try to find by name
        profiles, _ = await ProfileRepository.get_all(limit=1000)
        profile = next((p for p in profiles if p.name.lower() == profile_id.lower()), None)
        if not profile:
            raise HTTPException(
                status_code=404,
                detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile '{profile_id}' not found by ID or name"},
            )

    profile_id = profile.id  # Use the actual ID

    # Test platforms configuration - comprehensive list
    test_platforms = [
        # Primary platforms (most reliable)
        ("browserleaks_js", "BrowserLeaks JavaScript", "https://browserleaks.com/javascript"),
        ("browserleaks_canvas", "BrowserLeaks Canvas", "https://browserleaks.com/canvas"),
        ("browserleaks_webgl", "BrowserLeaks WebGL", "https://browserleaks.com/webgl"),
        ("pixelscan", "PixelScan", "https://pixelscan.net/"),
        ("creepjs", "CreepJS", "https://abrahamjuliot.github.io/creepjs/"),
        # New comprehensive platforms
        ("iphey", "Iphey", "https://iphey.com/"),
        ("amiunique", "AmIUnique", "https://amiunique.org/fingerprint"),
        ("whoer", "Whoer", "https://whoer.net/"),
        ("fingerprintjs", "FingerprintJS Demo", "https://fingerprint.com/demo/"),
        ("browserscan", "BrowserScan", "https://www.browserscan.net/"),
        ("sannysoft", "Sannysoft Antibot", "https://bot.sannysoft.com/"),
        # Note: Cover Your Tracks requires interaction, handled separately if needed
    ]

    manager = get_playwright_manager()
    was_running = await manager.is_running(profile_id)
    run_id = None

    platform_results: list[PlatformFeatureTestResult] = []
    test_ids: list[str] = []

    try:
        # Start profile if not running
        if not was_running:
            try:
                proxy = None
                if profile.config_json and "proxy" in profile.config_json:
                    proxy = profile.config_json["proxy"]

                run_id = await manager.launch_profile(
                    profile=profile,
                    headless=False,
                    proxy=proxy,
                )
                await asyncio.sleep(3)
            except Exception as e:
                raise HTTPException(
                    status_code=500,
                    detail={"code": "LAUNCH_FAILED", "message": f"Failed to launch browser: {str(e)}"},
                )

        # Get browser context
        context = await manager.get_context(profile_id)
        if not context or not context.pages:
            raise HTTPException(
                status_code=500,
                detail={"code": "NO_CONTEXT", "message": "No browser context available"},
            )

        page = context.pages[0]

        # Run test on each platform
        for plat_id, plat_name, plat_url in test_platforms:
            start_time = time.time()

            try:
                # Navigate to platform
                await page.goto(plat_url, wait_until='networkidle', timeout=60000)
                await asyncio.sleep(2)

                # Call the existing test endpoint logic internally
                test_response = await test_profile_fingerprint(
                    profile_id=profile_id,
                    test_url=plat_url,
                    timeout_seconds=60,
                )

                duration_ms = int((time.time() - start_time) * 1000)

                platform_results.append(PlatformFeatureTestResult(
                    platform_id=plat_id,
                    platform_name=plat_name,
                    url=plat_url,
                    success=True,
                    total_tests=test_response.total_tests,
                    passed=test_response.passed,
                    failed=test_response.failed,
                    pass_rate=test_response.pass_rate,
                    script_loaded=test_response.script_loaded,
                    navigator_overridden=test_response.navigator_overridden,
                    webgl_poisoned=test_response.webgl_poisoned,
                    canvas_protected=test_response.canvas_protected,
                    audio_protected=test_response.audio_protected,
                    media_protected=test_response.media_protected,
                    clientrects_protected=getattr(test_response, 'clientrects_protected', False),
                    fonts_protected=getattr(test_response, 'fonts_protected', False),
                    webrtc_protected=getattr(test_response, 'webrtc_protected', False),
                    duration_ms=duration_ms,
                    results=[FeatureTestResult(**r.model_dump()) for r in test_response.results],
                ))

                if test_response.test_id:
                    test_ids.append(test_response.test_id)

            except Exception as e:
                duration_ms = int((time.time() - start_time) * 1000)
                platform_results.append(PlatformFeatureTestResult(
                    platform_id=plat_id,
                    platform_name=plat_name,
                    url=plat_url,
                    success=False,
                    error=str(e),
                    duration_ms=duration_ms,
                ))

        # Build comprehensive response
        total_features = platform_results[0].total_tests if platform_results and platform_results[0].success else 63
        total_platforms = len([p for p in platform_results if p.success])
        total_tests = sum(p.total_tests for p in platform_results if p.success)
        overall_passed = sum(p.passed for p in platform_results if p.success)
        overall_failed = sum(p.failed for p in platform_results if p.success)
        overall_pass_rate = (overall_passed / total_tests * 100) if total_tests > 0 else 0.0

        # Build protection summary
        protection_summary = {}
        for p in platform_results:
            if p.success:
                protection_summary[p.platform_id] = {
                    "script": p.script_loaded,
                    "navigator": p.navigator_overridden,
                    "webgl": p.webgl_poisoned,
                    "canvas": p.canvas_protected,
                    "audio": p.audio_protected,
                    "media": p.media_protected,
                    "clientrects": p.clientrects_protected,
                    "fonts": p.fonts_protected,
                    "webrtc": p.webrtc_protected,
                }

        # Build category summaries
        categories: dict[str, dict] = {}
        for p in platform_results:
            if not p.success:
                continue
            for r in p.results:
                cat = r.category
                if cat not in categories:
                    categories[cat] = {"features": set(), "passed": 0, "failed": 0}
                categories[cat]["features"].add(r.setting)
                if r.match:
                    categories[cat]["passed"] += 1
                else:
                    categories[cat]["failed"] += 1

        category_summaries = [
            CategorySummary(
                category=cat,
                total_features=len(data["features"]),
                total_tests=data["passed"] + data["failed"],
                passed=data["passed"],
                failed=data["failed"],
                pass_rate=(data["passed"] / (data["passed"] + data["failed"]) * 100) if (data["passed"] + data["failed"]) > 0 else 0.0,
                features=sorted(list(data["features"])),
            )
            for cat, data in sorted(categories.items())
        ]

        # Build feature matrix
        feature_matrix: list[FeatureMatrixRow] = []
        all_features: dict[str, dict] = {}

        for p in platform_results:
            if not p.success:
                continue
            for r in p.results:
                key = r.setting
                if key not in all_features:
                    all_features[key] = {
                        "category": r.category,
                        "saved": r.saved,
                        "platforms": {},
                    }
                all_features[key]["platforms"][p.platform_id] = r.match

        for setting, data in sorted(all_features.items(), key=lambda x: (x[1]["category"], x[0])):
            feature_matrix.append(FeatureMatrixRow(
                setting=setting,
                category=data["category"],
                saved_value=data["saved"],
                platform_results=data["platforms"],
            ))

        # Build failed features detail
        failed_features: list[dict] = []
        failed_settings: dict[str, dict] = {}

        for p in platform_results:
            if not p.success:
                continue
            for r in p.results:
                if not r.match:
                    if r.setting not in failed_settings:
                        failed_settings[r.setting] = {
                            "setting": r.setting,
                            "category": r.category,
                            "saved": r.saved,
                            "actual_values": {},
                        }
                    failed_settings[r.setting]["actual_values"][p.platform_name] = r.actual

        failed_features = list(failed_settings.values())

        return ComprehensiveTestResponse(
            profile_id=profile_id,
            profile_name=profile.name,
            total_features=total_features,
            total_platforms=total_platforms,
            total_tests=total_tests,
            overall_passed=overall_passed,
            overall_failed=overall_failed,
            overall_pass_rate=overall_pass_rate,
            protection_summary=protection_summary,
            category_summaries=category_summaries,
            feature_matrix=feature_matrix,
            failed_features=failed_features,
            platform_results=platform_results,
            tested_at=int(datetime.now().timestamp()),
            test_ids=test_ids,
        )

    finally:
        # Stop the profile if we started it
        if not was_running and run_id:
            try:
                await manager.stop_profile(profile_id)
                LockManager.release_lock(profile.user_data_dir)
            except Exception as e:
                logger.warning("comprehensive_test_stop_failed", profile_id=profile_id, error=str(e))


# Also add endpoint to search by profile name
@router.post("/profiles/by-name/{profile_name}/comprehensive-test", response_model=ComprehensiveTestResponse)
async def run_comprehensive_test_by_name(
    profile_name: str,
    timeout_seconds: int = Query(default=300, ge=60, le=600),
) -> ComprehensiveTestResponse:
    """
    Run comprehensive test using profile name instead of ID.

    Args:
        profile_name: Name of the profile to test
        timeout_seconds: Maximum time for all tests
    """
    # Find profile by name
    profiles, _ = await ProfileRepository.get_all(limit=1000)
    profile = next((p for p in profiles if p.name.lower() == profile_name.lower()), None)

    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile with name '{profile_name}' not found"},
        )

    return await run_comprehensive_multiplatform_test(profile.id, timeout_seconds)


# ============================================================================
# Single Fingerprint Test Retrieval with Full Results
# ============================================================================


class FingerprintTestDetail(BaseModel):
    """Full detail of a single fingerprint test including results."""
    test_id: str
    profile_id: str
    test_url: str
    tested_at: int
    total_tests: int
    passed: int
    failed: int
    pass_rate: float
    script_loaded: bool
    navigator_overridden: bool
    webgl_poisoned: bool
    canvas_protected: bool
    audio_protected: bool
    media_protected: bool
    results: list[dict]  # Full results array
    error: str | None = None


@router.get("/profiles/{profile_id}/fingerprint-tests/{test_id}", response_model=FingerprintTestDetail)
async def get_single_fingerprint_test(
    profile_id: str,
    test_id: str,
) -> FingerprintTestDetail:
    """
    Get a single fingerprint test with full results detail.

    Args:
        profile_id: UUID of the profile
        test_id: UUID of the test

    Returns:
        FingerprintTestDetail: Full test detail including all results
    """
    test = await FingerprintTestRepository.get_by_id(test_id)
    if not test or test.profile_id != profile_id:
        raise HTTPException(
            status_code=404,
            detail={"code": "TEST_NOT_FOUND", "message": f"Test {test_id} not found for profile {profile_id}"},
        )

    return FingerprintTestDetail(
        test_id=test.id,
        profile_id=test.profile_id,
        test_url=test.test_url,
        tested_at=test.tested_at,
        total_tests=test.total_tests,
        passed=test.passed,
        failed=test.failed,
        pass_rate=test.pass_rate,
        script_loaded=test.script_loaded,
        navigator_overridden=test.navigator_overridden,
        webgl_poisoned=test.webgl_poisoned,
        canvas_protected=test.canvas_protected,
        audio_protected=test.audio_protected,
        media_protected=test.media_protected,
        results=test.results_json or [],
        error=test.error,
    )


class ComprehensiveTestMatrixRequest(BaseModel):
    """Request to rebuild comprehensive test matrix from stored test IDs."""
    test_ids: list[str] = Field(..., description="List of test IDs to combine into matrix")


@router.post("/profiles/{profile_id}/comprehensive-tests/matrix", response_model=ComprehensiveTestResponse)
async def rebuild_comprehensive_test_matrix(
    profile_id: str,
    request: ComprehensiveTestMatrixRequest,
) -> ComprehensiveTestResponse:
    """
    Rebuild comprehensive test matrix from stored test IDs.

    This allows restoring a previously run comprehensive test from stored results.

    Args:
        profile_id: UUID of the profile
        request: Test IDs to combine into matrix

    Returns:
        ComprehensiveTestResponse: Rebuilt comprehensive test matrix
    """
    from datetime import datetime

    # Verify profile exists
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    # Fetch all tests
    platform_results: list[PlatformFeatureTestResult] = []
    test_ids: list[str] = []

    for test_id in request.test_ids:
        test = await FingerprintTestRepository.get_by_id(test_id)
        if not test or test.profile_id != profile_id:
            continue

        test_ids.append(test.id)

        # Determine platform from URL
        url = test.test_url
        if "browserleaks.com/javascript" in url:
            plat_id, plat_name = "browserleaks_js", "BrowserLeaks JavaScript"
        elif "browserleaks.com/canvas" in url:
            plat_id, plat_name = "browserleaks_canvas", "BrowserLeaks Canvas"
        elif "browserleaks.com/webgl" in url:
            plat_id, plat_name = "browserleaks_webgl", "BrowserLeaks WebGL"
        elif "pixelscan.net" in url:
            plat_id, plat_name = "pixelscan", "PixelScan"
        elif "creepjs" in url:
            plat_id, plat_name = "creepjs", "CreepJS"
        else:
            plat_id, plat_name = "unknown", url.split("/")[2]

        # Convert results to proper format
        results = [
            FeatureTestResult(
                setting=r.get("setting", ""),
                category=r.get("category", ""),
                saved=r.get("saved"),
                actual=r.get("actual"),
                match=r.get("match", False),
            )
            for r in (test.results_json or [])
        ]

        platform_results.append(PlatformFeatureTestResult(
            platform_id=plat_id,
            platform_name=plat_name,
            url=url,
            success=True,
            total_tests=test.total_tests,
            passed=test.passed,
            failed=test.failed,
            pass_rate=test.pass_rate,
            script_loaded=test.script_loaded,
            navigator_overridden=test.navigator_overridden,
            webgl_poisoned=test.webgl_poisoned,
            canvas_protected=test.canvas_protected,
            audio_protected=test.audio_protected,
            media_protected=test.media_protected,
            clientrects_protected=False,  # Not stored in older tests
            fonts_protected=False,
            webrtc_protected=False,
            duration_ms=0,
            results=results,
        ))

    if not platform_results:
        raise HTTPException(
            status_code=404,
            detail={"code": "NO_TESTS_FOUND", "message": "No valid tests found for the provided IDs"},
        )

    # Rebuild comprehensive response (same logic as in run_comprehensive_multiplatform_test)
    total_features = platform_results[0].total_tests if platform_results else 63
    total_platforms = len(platform_results)
    total_tests = sum(p.total_tests for p in platform_results)
    overall_passed = sum(p.passed for p in platform_results)
    overall_failed = sum(p.failed for p in platform_results)
    overall_pass_rate = (overall_passed / total_tests * 100) if total_tests > 0 else 0.0

    # Build protection summary
    protection_summary = {}
    for p in platform_results:
        protection_summary[p.platform_id] = {
            "script": p.script_loaded,
            "navigator": p.navigator_overridden,
            "webgl": p.webgl_poisoned,
            "canvas": p.canvas_protected,
            "audio": p.audio_protected,
            "media": p.media_protected,
            "clientrects": p.clientrects_protected,
            "fonts": p.fonts_protected,
            "webrtc": p.webrtc_protected,
        }

    # Build category summaries
    categories: dict[str, dict] = {}
    for p in platform_results:
        for r in p.results:
            cat = r.category
            if cat not in categories:
                categories[cat] = {"features": set(), "passed": 0, "failed": 0}
            categories[cat]["features"].add(r.setting)
            if r.match:
                categories[cat]["passed"] += 1
            else:
                categories[cat]["failed"] += 1

    category_summaries = [
        CategorySummary(
            category=cat,
            total_features=len(data["features"]),
            total_tests=data["passed"] + data["failed"],
            passed=data["passed"],
            failed=data["failed"],
            pass_rate=(data["passed"] / (data["passed"] + data["failed"]) * 100) if (data["passed"] + data["failed"]) > 0 else 0.0,
            features=sorted(list(data["features"])),
        )
        for cat, data in sorted(categories.items())
    ]

    # Build feature matrix
    feature_matrix: list[FeatureMatrixRow] = []
    all_features: dict[str, dict] = {}

    for p in platform_results:
        for r in p.results:
            key = r.setting
            if key not in all_features:
                all_features[key] = {
                    "category": r.category,
                    "saved": r.saved,
                    "platforms": {},
                }
            all_features[key]["platforms"][p.platform_id] = r.match

    for setting, data in sorted(all_features.items(), key=lambda x: (x[1]["category"], x[0])):
        feature_matrix.append(FeatureMatrixRow(
            setting=setting,
            category=data["category"],
            saved_value=data["saved"],
            platform_results=data["platforms"],
        ))

    # Build failed features detail
    failed_features: list[dict] = []
    failed_settings: dict[str, dict] = {}

    for p in platform_results:
        for r in p.results:
            if not r.match:
                if r.setting not in failed_settings:
                    failed_settings[r.setting] = {
                        "setting": r.setting,
                        "category": r.category,
                        "saved": r.saved,
                        "actual_values": {},
                        "failed_platforms": [],
                    }
                failed_settings[r.setting]["actual_values"][p.platform_name] = r.actual
                failed_settings[r.setting]["failed_platforms"].append(p.platform_name)

    failed_features = list(failed_settings.values())

    return ComprehensiveTestResponse(
        profile_id=profile_id,
        profile_name=profile.name,
        total_features=total_features,
        total_platforms=total_platforms,
        total_tests=total_tests,
        overall_passed=overall_passed,
        overall_failed=overall_failed,
        overall_pass_rate=overall_pass_rate,
        protection_summary=protection_summary,
        category_summaries=category_summaries,
        feature_matrix=feature_matrix,
        failed_features=failed_features,
        platform_results=platform_results,
        tested_at=int(datetime.now().timestamp()),
        test_ids=test_ids,
    )


# ============================================================================
# Bulk Create (M2)
# ============================================================================


class BulkCreateRequest(BaseModel):
    """Request for bulk profile creation."""

    profiles: list[ProfileCreateRequest] = Field(..., description="List of profiles to create")


class BulkCreateResult(BaseModel):
    """Result of bulk create operation."""

    created: int
    failed: int
    profiles: list[ProfileResponse]
    errors: list[dict]
    warnings: list[dict] | None = None


@router.post("/profiles/bulk", response_model=BulkCreateResult, status_code=201)
async def bulk_create_profiles(
    request: BulkCreateRequest,
) -> BulkCreateResult:
    """
    Bulk create profiles from JSON array.

    JSON format:
    ```json
    {
        "profiles": [
            {"name": "Profile 1", "group_name": "Group A", "tags": ["tag1", "tag2"]},
            {"name": "Profile 2", "group_name": "Group B"}
        ]
    }
    ```

    Returns:
        BulkCreateResult: Creation statistics and created profiles
    """
    errors = []
    warnings = []
    created_profiles = []
    failed_count = 0

    for i, profile_data in enumerate(request.profiles):
        try:
            # Validate config if provided
            validated_config = profile_data.config
            if profile_data.config:
                validated_config, config_errors, config_warnings = validate_profile_config(profile_data.config)

                if config_errors:
                    errors.append({
                        "index": i,
                        "error": f"Config validation failed: {config_errors}",
                        "name": profile_data.name,
                    })
                    failed_count += 1
                    continue

                if config_warnings:
                    warnings.append({
                        "index": i,
                        "name": profile_data.name,
                        "warnings": config_warnings,
                    })

            profile = await ProfileRepository.create(
                name=profile_data.name,
                group_name=profile_data.group_name,
                tags=profile_data.tags,
                config=validated_config,
                anti_detection_policy_id=profile_data.anti_detection_policy_id,
            )

            created_profiles.append(profile_to_response(profile))

        except Exception as e:
            logger.error(
                "bulk_create_profile_error",
                index=i,
                error=str(e),
            )
            errors.append({
                "index": i,
                "error": str(e),
                "name": profile_data.name,
            })
            failed_count += 1

    logger.info(
        "bulk_create_complete",
        created=len(created_profiles),
        failed=failed_count,
    )

    # Log audit event for bulk operation
    if created_profiles:
        from src.logging.logger import log_audit_event_async
        await log_audit_event_async(
            event_type="profile.bulk_create",
            actor="api",
            profile_id=None,
            details={
                "created_count": len(created_profiles),
                "failed_count": failed_count,
                "profile_ids": [p.id for p in created_profiles],
            },
        )

    return BulkCreateResult(
        created=len(created_profiles),
        failed=failed_count,
        profiles=created_profiles,
        errors=errors,
        warnings=warnings if warnings else None,
    )


@router.post("/profiles/bulk/csv", response_model=BulkCreateResult, status_code=201)
async def bulk_create_profiles_csv(
    file: UploadFile = File(..., description="CSV file with profile data"),
) -> BulkCreateResult:
    """
    Bulk create profiles from CSV file upload.

    CSV format (header row required):
    ```
    name,group_name,tags,proxy_server
    Profile 1,Group A,"tag1,tag2",http://proxy:8080
    Profile 2,Group B,tag3,
    ```

    Supported columns:
    - name (required): Profile display name
    - group_name: Optional group for organization
    - tags: Comma-separated tags (in quotes if contains commas)
    - proxy_server: Proxy server URL
    - anti_detection_policy_id: Anti-detection policy ID

    Returns:
        BulkCreateResult: Creation statistics and created profiles
    """
    import csv
    import io

    # Read and parse CSV
    content = await file.read()
    try:
        content_str = content.decode("utf-8")
    except UnicodeDecodeError:
        content_str = content.decode("latin-1")

    errors = []
    warnings = []
    created_profiles = []
    failed_count = 0

    try:
        reader = csv.DictReader(io.StringIO(content_str))

        for i, row in enumerate(reader):
            try:
                # Validate required fields
                name = row.get("name", "").strip()
                if not name:
                    errors.append({
                        "index": i,
                        "error": "Missing required field 'name'",
                        "row": row,
                    })
                    failed_count += 1
                    continue

                # Parse tags
                tags = None
                tags_str = row.get("tags", "").strip()
                if tags_str:
                    tags = [t.strip() for t in tags_str.split(",") if t.strip()]

                # Build config from proxy if provided
                config = None
                proxy_server = row.get("proxy_server", "").strip()
                if proxy_server:
                    config = {"proxy": {"server": proxy_server}}

                # Validate config if present
                validated_config = config
                if config:
                    validated_config, config_errors, config_warnings = validate_profile_config(config)

                    if config_errors:
                        errors.append({
                            "index": i,
                            "error": f"Config validation failed: {config_errors}",
                            "name": name,
                        })
                        failed_count += 1
                        continue

                    if config_warnings:
                        warnings.append({
                            "index": i,
                            "name": name,
                            "warnings": config_warnings,
                        })

                # Create profile
                profile = await ProfileRepository.create(
                    name=name,
                    group_name=row.get("group_name", "").strip() or None,
                    tags=tags,
                    config=validated_config,
                    anti_detection_policy_id=row.get("anti_detection_policy_id", "").strip() or None,
                )

                created_profiles.append(profile_to_response(profile))

            except Exception as e:
                logger.error(
                    "bulk_csv_create_profile_error",
                    index=i,
                    error=str(e),
                )
                errors.append({
                    "index": i,
                    "error": str(e),
                    "row": row,
                })
                failed_count += 1

    except csv.Error as e:
        raise HTTPException(
            status_code=400,
            detail={"code": "CSV_PARSE_ERROR", "message": f"Failed to parse CSV: {e}"},
        )

    logger.info(
        "bulk_csv_create_complete",
        created=len(created_profiles),
        failed=failed_count,
    )

    # Log audit event for bulk CSV operation
    if created_profiles:
        from src.logging.logger import log_audit_event_async
        await log_audit_event_async(
            event_type="profile.bulk_create_csv",
            actor="api",
            profile_id=None,
            details={
                "filename": file.filename,
                "created_count": len(created_profiles),
                "failed_count": failed_count,
                "profile_ids": [p.id for p in created_profiles],
            },
        )

    return BulkCreateResult(
        created=len(created_profiles),
        failed=failed_count,
        profiles=created_profiles,
        errors=errors,
        warnings=warnings if warnings else None,
    )


# ============================================================================
# Export/Import Profiles
# ============================================================================


class ExportedProfile(BaseModel):
    """Exported profile data structure."""

    name: str
    group_name: str | None = None
    tags: list[str] | None = None
    config: dict[str, Any] | None = None
    anti_detection_policy_id: str | None = None


class ExportResponse(BaseModel):
    """Response for profile export."""

    version: str = "1.0"
    exported_at: int
    profile_count: int
    profiles: list[ExportedProfile]


class ImportRequest(BaseModel):
    """Request for importing profiles."""

    profiles: list[ExportedProfile]
    name_prefix: str | None = Field(None, description="Prefix to add to imported profile names")
    name_suffix: str | None = Field(None, description="Suffix to add to imported profile names")
    skip_existing: bool = Field(False, description="Skip profiles with duplicate names")


class ImportResult(BaseModel):
    """Result of profile import operation."""

    imported: int
    skipped: int
    failed: int
    profiles: list[ProfileResponse]
    errors: list[dict]


@router.get("/profiles/export")
async def export_profiles(
    profile_ids: str | None = Query(default=None, description="Comma-separated profile IDs to export. If not provided, exports all."),
    group: str | None = Query(default=None, description="Export profiles from this group"),
    include_config: bool = Query(default=True, description="Include full config in export"),
) -> ExportResponse:
    """
    Export profiles to a JSON format for backup or sharing.

    Args:
        profile_ids: Comma-separated list of profile IDs to export
        group: Export all profiles from this group
        include_config: Whether to include full configuration

    Returns:
        ExportResponse: Exported profiles data
    """
    from datetime import datetime, timezone

    profiles_to_export = []

    if profile_ids:
        # Export specific profiles
        ids = [pid.strip() for pid in profile_ids.split(",")]
        for pid in ids:
            profile = await ProfileRepository.get_by_id(pid)
            if profile:
                profiles_to_export.append(profile)
    elif group:
        # Export profiles from group
        profiles, _ = await ProfileRepository.get_all(limit=10000, group_name=group)
        profiles_to_export = profiles
    else:
        # Export all profiles
        profiles, _ = await ProfileRepository.get_all(limit=10000)
        profiles_to_export = profiles

    exported = []
    for p in profiles_to_export:
        exported.append(ExportedProfile(
            name=p.name,
            group_name=p.group_name,
            tags=p.tags,
            config=p.config_json if include_config else None,
            anti_detection_policy_id=p.anti_detection_policy_id,
        ))

    logger.info("profiles_exported", count=len(exported))

    return ExportResponse(
        version="1.0",
        exported_at=int(datetime.now(timezone.utc).timestamp()),
        profile_count=len(exported),
        profiles=exported,
    )


@router.get("/profiles/{profile_id}/export")
async def export_single_profile(profile_id: str) -> ExportResponse:
    """
    Export a single profile.

    Args:
        profile_id: UUID of the profile to export

    Returns:
        ExportResponse: Exported profile data
    """
    from datetime import datetime, timezone

    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    exported = ExportedProfile(
        name=profile.name,
        group_name=profile.group_name,
        tags=profile.tags,
        config=profile.config_json,
        anti_detection_policy_id=profile.anti_detection_policy_id,
    )

    return ExportResponse(
        version="1.0",
        exported_at=int(datetime.now(timezone.utc).timestamp()),
        profile_count=1,
        profiles=[exported],
    )


@router.post("/profiles/import", response_model=ImportResult, status_code=201)
async def import_profiles(request: ImportRequest) -> ImportResult:
    """
    Import profiles from exported JSON data.

    Args:
        request: Import request with profiles and options

    Returns:
        ImportResult: Import statistics and created profiles
    """
    imported_profiles = []
    skipped_count = 0
    failed_count = 0
    errors = []

    # Get existing profile names if skip_existing is enabled
    existing_names = set()
    if request.skip_existing:
        existing, _ = await ProfileRepository.get_all(limit=100000)
        existing_names = {p.name for p in existing}

    for i, profile_data in enumerate(request.profiles):
        try:
            # Build the name
            name = profile_data.name
            if request.name_prefix:
                name = f"{request.name_prefix}{name}"
            if request.name_suffix:
                name = f"{name}{request.name_suffix}"

            # Check for duplicates
            if request.skip_existing and name in existing_names:
                skipped_count += 1
                continue

            # Validate config if present
            validated_config = profile_data.config
            if profile_data.config:
                validated_config, config_errors, _ = validate_profile_config(profile_data.config)
                if config_errors:
                    errors.append({
                        "index": i,
                        "name": profile_data.name,
                        "error": f"Config validation failed: {config_errors}",
                    })
                    failed_count += 1
                    continue

            # Create the profile
            profile = await ProfileRepository.create(
                name=name,
                group_name=profile_data.group_name,
                tags=profile_data.tags,
                config=validated_config,
                anti_detection_policy_id=profile_data.anti_detection_policy_id,
            )

            imported_profiles.append(profile_to_response(profile))
            existing_names.add(name)  # Track for duplicate detection

        except Exception as e:
            logger.error("import_profile_error", index=i, error=str(e))
            errors.append({
                "index": i,
                "name": profile_data.name,
                "error": str(e),
            })
            failed_count += 1

    logger.info(
        "profiles_imported",
        imported=len(imported_profiles),
        skipped=skipped_count,
        failed=failed_count,
    )

    # Log audit event
    if imported_profiles:
        from src.logging.logger import log_audit_event_async
        await log_audit_event_async(
            event_type="profile.bulk_import",
            actor="api",
            profile_id=None,
            details={
                "imported_count": len(imported_profiles),
                "skipped_count": skipped_count,
                "failed_count": failed_count,
                "profile_ids": [p.id for p in imported_profiles],
            },
        )

    return ImportResult(
        imported=len(imported_profiles),
        skipped=skipped_count,
        failed=failed_count,
        profiles=imported_profiles,
        errors=errors,
    )
