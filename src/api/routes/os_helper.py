"""
OS Helper Endpoints

Provides OS-level modification management:
- MAC address changes
- Device name changes
- Firewall rule management
- Action tracking and rollback

Implementation: M4 milestone
"""

from typing import Any

import structlog
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from src.db.os_helper_action_repository import (
    OSHelperActionRepository,
    ACTION_TYPE_MAC_CHANGE,
    ACTION_TYPE_DEVICE_NAME,
    ACTION_TYPE_FIREWALL_RULE,
    STATUS_APPLIED,
    STATUS_PENDING,
)
from src.native_client.os_helper_client import get_os_helper_client

router = APIRouter()
logger = structlog.get_logger(__name__)


# ============================================================================
# Schemas
# ============================================================================


class OSHelperStatusResponse(BaseModel):
    """OS Helper service status response."""

    available: bool
    requires_elevation: bool = True
    pending_actions: int = 0
    message: str | None = None


class NetworkAdapterInfo(BaseModel):
    """Network adapter information."""

    name: str
    description: str | None = None
    mac_address: str | None = None
    status: str = "unknown"  # up, down, unknown


class NetworkAdaptersResponse(BaseModel):
    """Response for listing network adapters."""

    adapters: list[NetworkAdapterInfo]


class MACChangeRequest(BaseModel):
    """Request for MAC address change."""

    profile_id: str = Field(..., description="Profile ID to associate with this change")
    adapter_name: str = Field(..., description="Network adapter name")
    new_mac: str = Field(
        ...,
        description="New MAC address",
        pattern=r"^([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})$",
        json_schema_extra={"example": "AA:BB:CC:DD:EE:FF"},
    )


class DeviceNameChangeRequest(BaseModel):
    """Request for device name change."""

    profile_id: str = Field(..., description="Profile ID to associate with this change")
    new_name: str = Field(
        ...,
        min_length=1,
        max_length=15,
        description="New device name",
    )


class FirewallRulesRequest(BaseModel):
    """Request for firewall rules."""

    profile_id: str = Field(..., description="Profile ID to associate with these rules")
    port_start: int = Field(..., ge=1024, le=65535, description="Start of port range")
    port_end: int = Field(..., ge=1024, le=65535, description="End of port range")
    direction: str = Field(
        default="both",
        description="Rule direction: 'inbound', 'outbound', or 'both'",
    )


class OSHelperActionResponse(BaseModel):
    """Response for OS helper action."""

    id: str
    profile_id: str
    action_type: str
    params: dict[str, Any] | None = None
    original_value: str | None = None
    status: str
    created_at: int
    updated_at: int


class OSHelperActionsListResponse(BaseModel):
    """Response for listing OS helper actions."""

    items: list[OSHelperActionResponse]
    total: int
    limit: int
    offset: int
    has_more: bool


class RollbackResponse(BaseModel):
    """Response for rollback operations."""

    success: bool
    action_id: str | None = None
    profile_id: str | None = None
    rolled_back: int = 0
    failed: int = 0
    errors: list[str] | None = None


# ============================================================================
# Endpoints
# ============================================================================


@router.get("/os-helper/status", response_model=OSHelperStatusResponse)
async def get_os_helper_status() -> OSHelperStatusResponse:
    """
    Get OS Helper service status.

    Returns:
        OSHelperStatusResponse: Service status information
    """
    os_client = get_os_helper_client()
    status = await os_client.get_status()

    # Get pending action count
    actions, total = await OSHelperActionRepository.get_all(
        limit=1,
        status_filter=STATUS_APPLIED,
    )

    return OSHelperStatusResponse(
        available=status.get("available", False),
        requires_elevation=status.get("requires_elevation", True),
        pending_actions=total,
        message=status.get("message"),
    )


@router.get("/os-helper/adapters", response_model=NetworkAdaptersResponse)
async def list_network_adapters() -> NetworkAdaptersResponse:
    """
    List available network adapters.

    Returns:
        NetworkAdaptersResponse: List of network adapters with their MAC addresses
    """
    os_client = get_os_helper_client()

    try:
        adapters = await os_client.get_network_adapters()
        return NetworkAdaptersResponse(
            adapters=[
                NetworkAdapterInfo(
                    name=a.get("name", "Unknown"),
                    description=a.get("description"),
                    mac_address=a.get("mac_address"),
                    status=a.get("status", "unknown"),
                )
                for a in adapters
            ]
        )
    except NotImplementedError:
        return NetworkAdaptersResponse(
            adapters=[
                NetworkAdapterInfo(
                    name="Not Available",
                    description="OS Helper not implemented",
                    status="unknown",
                )
            ]
        )
    except Exception as e:
        logger.error("list_adapters_failed", error=str(e))
        raise HTTPException(
            status_code=500,
            detail={
                "code": "ADAPTER_LIST_FAILED",
                "message": f"Failed to list adapters: {str(e)}",
            },
        )


@router.post("/os-helper/mac-change", response_model=OSHelperActionResponse, status_code=201)
async def change_mac_address(request: MACChangeRequest) -> OSHelperActionResponse:
    """
    Change MAC address for a network adapter.

    This operation requires administrative privileges.
    The original MAC address is stored for rollback.

    Args:
        request: MAC change parameters

    Returns:
        OSHelperActionResponse: Action tracking information
    """
    os_client = get_os_helper_client()

    # Create pending action
    action = await OSHelperActionRepository.create(
        profile_id=request.profile_id,
        action_type=ACTION_TYPE_MAC_CHANGE,
        params={
            "adapter_name": request.adapter_name,
            "new_mac": request.new_mac,
        },
        status=STATUS_PENDING,
    )

    try:
        result = await os_client.apply_mac_change(
            profile_id=request.profile_id,
            adapter_name=request.adapter_name,
            new_mac=request.new_mac,
        )

        # Update action with original value and applied status
        action = await OSHelperActionRepository.mark_applied(
            action_id=action.id,
            original_value=result.get("original_mac", ""),
        )

        logger.info(
            "mac_change_applied",
            action_id=action.id,
            profile_id=request.profile_id,
            adapter=request.adapter_name,
        )

        return OSHelperActionResponse(
            id=action.id,
            profile_id=action.profile_id,
            action_type=action.action_type,
            params=action.params,
            original_value=action.original_value,
            status=action.status,
            created_at=action.created_at,
            updated_at=action.updated_at,
        )

    except NotImplementedError:
        await OSHelperActionRepository.mark_failed(action.id)
        raise HTTPException(
            status_code=501,
            detail={
                "code": "NOT_IMPLEMENTED",
                "message": "MAC address change not yet implemented in OS Helper",
            },
        )
    except Exception as e:
        await OSHelperActionRepository.mark_failed(action.id)
        logger.error("mac_change_failed", action_id=action.id, error=str(e))
        raise HTTPException(
            status_code=500,
            detail={
                "code": "MAC_CHANGE_FAILED",
                "message": f"Failed to change MAC address: {str(e)}",
            },
        )


@router.post("/os-helper/device-name", response_model=OSHelperActionResponse, status_code=201)
async def change_device_name(request: DeviceNameChangeRequest) -> OSHelperActionResponse:
    """
    Change the device/computer name.

    This operation requires administrative privileges.
    Note: Full effect may require a system restart.

    Args:
        request: Device name change parameters

    Returns:
        OSHelperActionResponse: Action tracking information
    """
    os_client = get_os_helper_client()

    # Create pending action
    action = await OSHelperActionRepository.create(
        profile_id=request.profile_id,
        action_type=ACTION_TYPE_DEVICE_NAME,
        params={
            "new_name": request.new_name,
        },
        status=STATUS_PENDING,
    )

    try:
        result = await os_client.apply_device_name_change(
            profile_id=request.profile_id,
            new_name=request.new_name,
        )

        # Update action with original value and applied status
        action = await OSHelperActionRepository.mark_applied(
            action_id=action.id,
            original_value=result.get("original_name", ""),
        )

        logger.info(
            "device_name_change_applied",
            action_id=action.id,
            profile_id=request.profile_id,
            new_name=request.new_name,
        )

        return OSHelperActionResponse(
            id=action.id,
            profile_id=action.profile_id,
            action_type=action.action_type,
            params=action.params,
            original_value=action.original_value,
            status=action.status,
            created_at=action.created_at,
            updated_at=action.updated_at,
        )

    except NotImplementedError:
        await OSHelperActionRepository.mark_failed(action.id)
        raise HTTPException(
            status_code=501,
            detail={
                "code": "NOT_IMPLEMENTED",
                "message": "Device name change not yet implemented in OS Helper",
            },
        )
    except Exception as e:
        await OSHelperActionRepository.mark_failed(action.id)
        logger.error("device_name_change_failed", action_id=action.id, error=str(e))
        raise HTTPException(
            status_code=500,
            detail={
                "code": "DEVICE_NAME_CHANGE_FAILED",
                "message": f"Failed to change device name: {str(e)}",
            },
        )


@router.post("/os-helper/firewall-rules", response_model=OSHelperActionResponse, status_code=201)
async def add_firewall_rules(request: FirewallRulesRequest) -> OSHelperActionResponse:
    """
    Add firewall rules for a port range.

    This operation requires administrative privileges.
    Rules are named with the profile ID for easy cleanup.

    Args:
        request: Firewall rules parameters

    Returns:
        OSHelperActionResponse: Action tracking information
    """
    # Validate port range
    if request.port_end < request.port_start:
        raise HTTPException(
            status_code=400,
            detail={
                "code": "INVALID_PORT_RANGE",
                "message": "port_end must be greater than or equal to port_start",
            },
        )

    os_client = get_os_helper_client()

    # Create pending action
    action = await OSHelperActionRepository.create(
        profile_id=request.profile_id,
        action_type=ACTION_TYPE_FIREWALL_RULE,
        params={
            "port_start": request.port_start,
            "port_end": request.port_end,
            "direction": request.direction,
        },
        status=STATUS_PENDING,
    )

    try:
        result = await os_client.apply_firewall_rules(
            profile_id=request.profile_id,
            port_range=(request.port_start, request.port_end),
        )

        # Update action with rule names and applied status
        rule_names = result.get("rule_names", [])
        action = await OSHelperActionRepository.mark_applied(
            action_id=action.id,
            original_value=",".join(rule_names),
        )

        logger.info(
            "firewall_rules_applied",
            action_id=action.id,
            profile_id=request.profile_id,
            port_range=f"{request.port_start}-{request.port_end}",
        )

        return OSHelperActionResponse(
            id=action.id,
            profile_id=action.profile_id,
            action_type=action.action_type,
            params=action.params,
            original_value=action.original_value,
            status=action.status,
            created_at=action.created_at,
            updated_at=action.updated_at,
        )

    except NotImplementedError:
        await OSHelperActionRepository.mark_failed(action.id)
        raise HTTPException(
            status_code=501,
            detail={
                "code": "NOT_IMPLEMENTED",
                "message": "Firewall rules not yet implemented in OS Helper",
            },
        )
    except Exception as e:
        await OSHelperActionRepository.mark_failed(action.id)
        logger.error("firewall_rules_failed", action_id=action.id, error=str(e))
        raise HTTPException(
            status_code=500,
            detail={
                "code": "FIREWALL_RULES_FAILED",
                "message": f"Failed to add firewall rules: {str(e)}",
            },
        )


@router.get("/os-helper/actions", response_model=OSHelperActionsListResponse)
async def list_actions(
    limit: int = Query(default=100, le=1000, ge=1),
    offset: int = Query(default=0, ge=0),
    status: str | None = Query(None, description="Filter by status"),
    action_type: str | None = Query(None, description="Filter by action type"),
) -> OSHelperActionsListResponse:
    """
    List all OS helper actions.

    Args:
        limit: Maximum number of actions to return
        offset: Number of actions to skip
        status: Filter by status (pending, applied, rolled_back, failed)
        action_type: Filter by type (mac_change, device_name, firewall_rule)

    Returns:
        OSHelperActionsListResponse: List of actions
    """
    actions, total = await OSHelperActionRepository.get_all(
        limit=limit,
        offset=offset,
        status_filter=status,
        action_type_filter=action_type,
    )

    items = [
        OSHelperActionResponse(
            id=a.id,
            profile_id=a.profile_id,
            action_type=a.action_type,
            params=a.params,
            original_value=a.original_value,
            status=a.status,
            created_at=a.created_at,
            updated_at=a.updated_at,
        )
        for a in actions
    ]

    return OSHelperActionsListResponse(
        items=items,
        total=total,
        limit=limit,
        offset=offset,
        has_more=(offset + len(items)) < total,
    )


@router.post("/os-helper/actions/{action_id}/rollback", response_model=RollbackResponse)
async def rollback_action(action_id: str) -> RollbackResponse:
    """
    Rollback a single action.

    Args:
        action_id: Action ID to rollback

    Returns:
        RollbackResponse: Rollback result
    """
    action = await OSHelperActionRepository.get_by_id(action_id)

    if not action:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "ACTION_NOT_FOUND",
                "message": f"Action {action_id} not found",
            },
        )

    if action.status != STATUS_APPLIED:
        raise HTTPException(
            status_code=400,
            detail={
                "code": "INVALID_ACTION_STATUS",
                "message": f"Cannot rollback action with status '{action.status}'. Only 'applied' actions can be rolled back.",
            },
        )

    os_client = get_os_helper_client()

    try:
        await os_client.rollback_action(action_id)
        await OSHelperActionRepository.mark_rolled_back(action_id)

        logger.info("action_rolled_back", action_id=action_id)

        return RollbackResponse(
            success=True,
            action_id=action_id,
            rolled_back=1,
        )

    except NotImplementedError:
        return RollbackResponse(
            success=False,
            action_id=action_id,
            errors=["Rollback not yet implemented in OS Helper"],
        )
    except Exception as e:
        logger.error("rollback_failed", action_id=action_id, error=str(e))
        return RollbackResponse(
            success=False,
            action_id=action_id,
            errors=[str(e)],
        )


@router.post("/os-helper/profiles/{profile_id}/rollback", response_model=RollbackResponse)
async def rollback_profile_actions(profile_id: str) -> RollbackResponse:
    """
    Rollback all applied actions for a profile.

    This is typically called when stopping a profile to restore
    the system to its original state.

    Args:
        profile_id: Profile ID

    Returns:
        RollbackResponse: Rollback results
    """
    # Get all pending rollbacks for profile
    actions = await OSHelperActionRepository.get_pending_rollbacks(profile_id)

    if not actions:
        return RollbackResponse(
            success=True,
            profile_id=profile_id,
            rolled_back=0,
            failed=0,
        )

    os_client = get_os_helper_client()
    rolled_back = 0
    failed = 0
    errors = []

    # Rollback in reverse order (last applied first)
    for action in reversed(actions):
        try:
            await os_client.rollback_action(action.id)
            await OSHelperActionRepository.mark_rolled_back(action.id)
            rolled_back += 1
            logger.info("action_rolled_back", action_id=action.id, profile_id=profile_id)
        except NotImplementedError:
            errors.append(f"Rollback not implemented for action {action.id}")
            failed += 1
        except Exception as e:
            errors.append(f"Failed to rollback action {action.id}: {str(e)}")
            failed += 1
            logger.error("rollback_failed", action_id=action.id, error=str(e))

    logger.info(
        "profile_rollback_complete",
        profile_id=profile_id,
        rolled_back=rolled_back,
        failed=failed,
    )

    return RollbackResponse(
        success=failed == 0,
        profile_id=profile_id,
        rolled_back=rolled_back,
        failed=failed,
        errors=errors if errors else None,
    )
