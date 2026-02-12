"""
Anti-Detection Endpoints

Provides anti-detection policy management and testing:
- CRUD operations for anti-detection policies
- Anti-detection testing endpoint
- Configuration validation

Implementation: M3 milestone
"""

import uuid
from datetime import datetime
from typing import Any

import structlog
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from src.anti_detect.presets import get_preset, get_preset_names, merge_with_preset
from src.anti_detect.script_generator import generate_anti_detect_script
from src.anti_detect.seed_manager import generate_seed
from src.anti_detect.validator import validate_policy_config, validate_techniques
from src.db.anti_detection_policy_repository import AntiDetectionPolicyRepository

router = APIRouter()
logger = structlog.get_logger(__name__)


# ============================================================================
# Schemas
# ============================================================================


class AntiDetectionPolicy(BaseModel):
    """Anti-detection policy schema."""

    id: str
    name: str
    enabled: bool = False
    seed: str | None = None
    techniques: dict[str, Any] | None = None
    aggressiveness: str = "balanced"  # qa, balanced, aggressive
    last_test: dict[str, Any] | None = None
    created_at: int | None = None


class AntiDetectionPolicyCreate(BaseModel):
    """Request schema for creating a policy."""

    name: str
    enabled: bool = False
    seed: str | None = None
    techniques: dict[str, Any] | None = None
    aggressiveness: str = "balanced"


class AntiDetectionPolicyUpdate(BaseModel):
    """Request schema for updating a policy."""

    name: str | None = None
    enabled: bool | None = None
    seed: str | None = None
    techniques: dict[str, Any] | None = None
    aggressiveness: str | None = None


class AntiDetectTestRequest(BaseModel):
    """Request for anti-detection test."""

    profile_id: str | None = None
    policy_id: str | None = None
    techniques: dict[str, Any] | None = None
    aggressiveness: str = "balanced"


class AntiDetectTestReport(BaseModel):
    """Response for anti-detection test."""

    test_id: str
    policy_id: str | None
    ts: int
    seed: str
    aggressiveness: str
    techniques_applied: list[str]
    script_size: int
    validation: dict[str, Any]


class ValidateRequest(BaseModel):
    """Request for configuration validation."""

    techniques: dict[str, Any] | None = None
    aggressiveness: str | None = None


class ValidateResponse(BaseModel):
    """Response for configuration validation."""

    valid: bool
    errors: list[str] | None = None
    warnings: list[str] | None = None


class PolicyListResponse(BaseModel):
    """Response for listing policies."""

    items: list[AntiDetectionPolicy]
    total: int
    limit: int
    offset: int
    has_more: bool


class PresetInfo(BaseModel):
    """Info about a preset."""

    name: str
    description: str
    aggressiveness: str


# ============================================================================
# Endpoints
# ============================================================================


@router.get("/anti-detection/policies", response_model=PolicyListResponse)
async def list_policies(
    limit: int = Query(default=100, le=1000, ge=1),
    offset: int = Query(default=0, ge=0),
    enabled_only: bool = Query(default=False),
) -> PolicyListResponse:
    """
    List all anti-detection policies.

    Args:
        limit: Maximum number of policies to return
        offset: Number of policies to skip
        enabled_only: Only return enabled policies

    Returns:
        PolicyListResponse: Paginated list of policies
    """
    policies, total = await AntiDetectionPolicyRepository.get_all(
        limit=limit,
        offset=offset,
        enabled_only=enabled_only,
    )

    items = [
        AntiDetectionPolicy(
            id=p.id,
            name=p.name,
            enabled=p.enabled,
            seed=p.seed,
            techniques=p.techniques,
            aggressiveness=p.aggressiveness,
            last_test=p.last_test,
            created_at=p.created_at,
        )
        for p in policies
    ]

    return PolicyListResponse(
        items=items,
        total=total,
        limit=limit,
        offset=offset,
        has_more=(offset + len(items)) < total,
    )


@router.post("/anti-detection/policies", response_model=AntiDetectionPolicy, status_code=201)
async def create_policy(request: AntiDetectionPolicyCreate) -> AntiDetectionPolicy:
    """
    Create a new anti-detection policy.

    Args:
        request: Policy creation parameters

    Returns:
        AntiDetectionPolicy: Created policy
    """
    # Generate seed if not provided
    seed = request.seed or generate_seed()

    # Get techniques from preset if not provided
    techniques = request.techniques
    if techniques is None:
        preset = get_preset(request.aggressiveness)
        if preset:
            techniques = preset.get("techniques", {})

    # Validate configuration
    if techniques:
        validation = validate_techniques(techniques)
        if not validation.valid:
            raise HTTPException(
                status_code=400,
                detail={
                    "code": "INVALID_CONFIG",
                    "message": "Configuration validation failed",
                    "errors": validation.errors,
                },
            )

    policy = await AntiDetectionPolicyRepository.create(
        name=request.name,
        enabled=request.enabled,
        seed=seed,
        techniques=techniques,
        aggressiveness=request.aggressiveness,
    )

    logger.info(
        "anti_detection_policy_created",
        policy_id=policy.id,
        name=policy.name,
        aggressiveness=policy.aggressiveness,
    )

    return AntiDetectionPolicy(
        id=policy.id,
        name=policy.name,
        enabled=policy.enabled,
        seed=policy.seed,
        techniques=policy.techniques,
        aggressiveness=policy.aggressiveness,
        last_test=policy.last_test,
        created_at=policy.created_at,
    )


@router.get("/anti-detection/policies/{policy_id}", response_model=AntiDetectionPolicy)
async def get_policy(policy_id: str) -> AntiDetectionPolicy:
    """
    Get anti-detection policy by ID.

    Args:
        policy_id: UUID of the policy

    Returns:
        AntiDetectionPolicy: Policy details
    """
    policy = await AntiDetectionPolicyRepository.get_by_id(policy_id)

    if not policy:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "POLICY_NOT_FOUND",
                "message": f"Policy {policy_id} not found",
            },
        )

    return AntiDetectionPolicy(
        id=policy.id,
        name=policy.name,
        enabled=policy.enabled,
        seed=policy.seed,
        techniques=policy.techniques,
        aggressiveness=policy.aggressiveness,
        last_test=policy.last_test,
        created_at=policy.created_at,
    )


@router.put("/anti-detection/policies/{policy_id}", response_model=AntiDetectionPolicy)
async def update_policy(
    policy_id: str,
    request: AntiDetectionPolicyUpdate,
) -> AntiDetectionPolicy:
    """
    Update an anti-detection policy.

    Args:
        policy_id: UUID of the policy
        request: Update parameters

    Returns:
        AntiDetectionPolicy: Updated policy
    """
    # Check policy exists
    existing = await AntiDetectionPolicyRepository.get_by_id(policy_id)
    if not existing:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "POLICY_NOT_FOUND",
                "message": f"Policy {policy_id} not found",
            },
        )

    # Validate techniques if provided
    if request.techniques:
        validation = validate_techniques(request.techniques)
        if not validation.valid:
            raise HTTPException(
                status_code=400,
                detail={
                    "code": "INVALID_CONFIG",
                    "message": "Configuration validation failed",
                    "errors": validation.errors,
                },
            )

    policy = await AntiDetectionPolicyRepository.update(
        policy_id=policy_id,
        name=request.name,
        enabled=request.enabled,
        seed=request.seed,
        techniques=request.techniques,
        aggressiveness=request.aggressiveness,
    )

    if not policy:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "POLICY_NOT_FOUND",
                "message": f"Policy {policy_id} not found",
            },
        )

    logger.info("anti_detection_policy_updated", policy_id=policy_id)

    return AntiDetectionPolicy(
        id=policy.id,
        name=policy.name,
        enabled=policy.enabled,
        seed=policy.seed,
        techniques=policy.techniques,
        aggressiveness=policy.aggressiveness,
        last_test=policy.last_test,
        created_at=policy.created_at,
    )


@router.delete("/anti-detection/policies/{policy_id}", status_code=204)
async def delete_policy(policy_id: str) -> None:
    """
    Delete an anti-detection policy.

    Args:
        policy_id: UUID of the policy to delete
    """
    deleted = await AntiDetectionPolicyRepository.delete(policy_id)

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "POLICY_NOT_FOUND",
                "message": f"Policy {policy_id} not found",
            },
        )

    logger.info("anti_detection_policy_deleted", policy_id=policy_id)


@router.post("/anti-detection/test", response_model=AntiDetectTestReport)
async def test_anti_detection(request: AntiDetectTestRequest) -> AntiDetectTestReport:
    """
    Generate and validate anti-detection configuration.

    Creates a test report showing what would be applied without
    actually launching a browser.

    Args:
        request: Test parameters including optional policy_id or techniques

    Returns:
        AntiDetectTestReport: Test results with configuration details
    """
    test_id = str(uuid.uuid4())
    policy_id = request.policy_id
    seed = None
    aggressiveness = request.aggressiveness
    techniques = request.techniques

    # If policy_id provided, get policy configuration
    if policy_id:
        policy = await AntiDetectionPolicyRepository.get_by_id(policy_id)
        if not policy:
            raise HTTPException(
                status_code=404,
                detail={
                    "code": "POLICY_NOT_FOUND",
                    "message": f"Policy {policy_id} not found",
                },
            )
        seed = policy.seed
        aggressiveness = policy.aggressiveness
        techniques = policy.techniques

    # Generate seed if not set
    if not seed:
        seed = generate_seed()

    # Get techniques from preset if not provided
    if techniques is None:
        preset = get_preset(aggressiveness)
        if preset:
            techniques = preset.get("techniques", {})

    # Validate configuration
    validation = validate_techniques(techniques or {})

    # Generate the script to get size and check for errors
    try:
        script = generate_anti_detect_script(
            seed=seed,
            techniques=techniques,
            aggressiveness=aggressiveness,
        )
        script_size = len(script)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail={
                "code": "SCRIPT_GENERATION_FAILED",
                "message": f"Failed to generate script: {str(e)}",
            },
        )

    # Determine which techniques are applied
    techniques_applied = []
    if techniques:
        for name, config in techniques.items():
            if isinstance(config, dict) and config.get("enabled", False):
                techniques_applied.append(name)

    # Update policy's last_test if policy_id was provided
    if policy_id:
        test_results = {
            "test_id": test_id,
            "ts": int(datetime.utcnow().timestamp()),
            "techniques_applied": techniques_applied,
            "validation": {
                "valid": validation.valid,
                "errors": validation.errors,
                "warnings": validation.warnings,
            },
        }
        await AntiDetectionPolicyRepository.update_last_test(policy_id, test_results)

    logger.info(
        "anti_detection_test_run",
        test_id=test_id,
        policy_id=policy_id,
        aggressiveness=aggressiveness,
        techniques_count=len(techniques_applied),
    )

    return AntiDetectTestReport(
        test_id=test_id,
        policy_id=policy_id,
        ts=int(datetime.utcnow().timestamp()),
        seed=seed,
        aggressiveness=aggressiveness,
        techniques_applied=techniques_applied,
        script_size=script_size,
        validation={
            "valid": validation.valid,
            "errors": validation.errors,
            "warnings": validation.warnings,
        },
    )


@router.post("/anti-detection/validate", response_model=ValidateResponse)
async def validate_config(request: ValidateRequest) -> ValidateResponse:
    """
    Validate an anti-detection configuration.

    Checks the configuration for consistency and potential issues
    without applying it to a profile.

    Args:
        request: Configuration to validate

    Returns:
        ValidateResponse: Validation results
    """
    techniques = request.techniques

    # If no techniques provided, use preset
    if techniques is None and request.aggressiveness:
        preset = get_preset(request.aggressiveness)
        if preset:
            techniques = preset.get("techniques", {})

    if techniques is None:
        return ValidateResponse(
            valid=True,
            errors=None,
            warnings=["No techniques specified, nothing to validate."],
        )

    result = validate_techniques(techniques)

    logger.info(
        "anti_detection_config_validated",
        valid=result.valid,
        errors_count=len(result.errors),
        warnings_count=len(result.warnings),
    )

    return ValidateResponse(
        valid=result.valid,
        errors=result.errors if result.errors else None,
        warnings=result.warnings if result.warnings else None,
    )


@router.get("/anti-detection/presets", response_model=list[PresetInfo])
async def list_presets() -> list[PresetInfo]:
    """
    List available anti-detection presets.

    Returns:
        list: List of preset information
    """
    presets = []
    for name in get_preset_names():
        preset = get_preset(name)
        if preset:
            presets.append(
                PresetInfo(
                    name=preset.get("name", name),
                    description=preset.get("description", ""),
                    aggressiveness=preset.get("aggressiveness", name),
                )
            )
    return presets


@router.get("/anti-detection/presets/{preset_name}")
async def get_preset_config(preset_name: str) -> dict[str, Any]:
    """
    Get full configuration for a preset.

    Args:
        preset_name: Name of the preset

    Returns:
        dict: Full preset configuration
    """
    preset = get_preset(preset_name)
    if not preset:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "PRESET_NOT_FOUND",
                "message": f"Preset '{preset_name}' not found. Available: {get_preset_names()}",
            },
        )
    return preset


@router.post("/anti-detection/generate-script")
async def generate_script(
    policy_id: str | None = None,
    aggressiveness: str = "balanced",
    seed: str | None = None,
) -> dict[str, Any]:
    """
    Generate anti-detection JavaScript code.

    Args:
        policy_id: Optional policy ID to use
        aggressiveness: Preset to use if no policy
        seed: Optional seed (generated if not provided)

    Returns:
        dict: Generated script and metadata
    """
    techniques = None

    if policy_id:
        policy = await AntiDetectionPolicyRepository.get_by_id(policy_id)
        if not policy:
            raise HTTPException(
                status_code=404,
                detail={
                    "code": "POLICY_NOT_FOUND",
                    "message": f"Policy {policy_id} not found",
                },
            )
        seed = policy.seed
        aggressiveness = policy.aggressiveness
        techniques = policy.techniques

    if not seed:
        seed = generate_seed()

    script = generate_anti_detect_script(
        seed=seed,
        techniques=techniques,
        aggressiveness=aggressiveness,
    )

    return {
        "script": script,
        "seed": seed,
        "aggressiveness": aggressiveness,
        "size_bytes": len(script),
    }
