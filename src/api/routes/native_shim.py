"""
NativeShim Control Endpoints

Provides NativeShim service control and endpoint management:
- Service status and control
- Endpoint allocation and release
- Active endpoint monitoring

Implementation: M4 milestone
"""

from typing import Any

import structlog
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from src.db.native_shim_instance_repository import NativeShimInstanceRepository
from src.db.tls_profile_repository import TLSProfileRepository
from src.db.dns_resolver_repository import DNSResolverRepository
from src.native_client.shim_client import get_shim_client

router = APIRouter()
logger = structlog.get_logger(__name__)


# ============================================================================
# Schemas
# ============================================================================


class NativeShimStatusResponse(BaseModel):
    """NativeShim service status response."""

    running: bool
    version: str | None = None
    uptime_seconds: int | None = None
    active_endpoints: int = 0
    message: str | None = None


class EndpointResponse(BaseModel):
    """Endpoint allocation response."""

    endpoint_id: str
    profile_id: str
    port: int
    status: str = "active"
    tls_profile_id: str | None = None
    dns_resolver_id: str | None = None
    created_at: int


class EndpointAllocateRequest(BaseModel):
    """Request schema for allocating an endpoint."""

    profile_id: str = Field(..., description="Profile ID to allocate endpoint for")
    tls_profile_id: str | None = Field(None, description="TLS profile to apply")
    dns_resolver_id: str | None = Field(None, description="DNS resolver to use")
    stun_config: dict[str, Any] | None = Field(
        None,
        description="STUN/TURN configuration",
        json_schema_extra={
            "example": {
                "rewrite_enabled": True,
            }
        },
    )


class EndpointListResponse(BaseModel):
    """Response for listing endpoints."""

    items: list[EndpointResponse]
    total: int


# ============================================================================
# Endpoints
# ============================================================================


@router.get("/native-shim/status", response_model=NativeShimStatusResponse)
async def get_native_shim_status() -> NativeShimStatusResponse:
    """
    Get NativeShim service status.

    Returns:
        NativeShimStatusResponse: Service status information
    """
    shim_client = get_shim_client()
    status = await shim_client.get_status()

    # Get active endpoint count from database
    instances, total = await NativeShimInstanceRepository.get_all(limit=1)

    return NativeShimStatusResponse(
        running=status.get("running", False),
        version=status.get("version"),
        uptime_seconds=status.get("uptime_seconds"),
        active_endpoints=total,
        message=status.get("message"),
    )


@router.post("/native-shim/start")
async def start_native_shim() -> dict[str, Any]:
    """
    Start the NativeShim service.

    Note: This requires administrative privileges and may prompt for elevation.

    Returns:
        dict: Start operation result
    """
    shim_client = get_shim_client()

    try:
        result = await shim_client.start_service()
        logger.info("native_shim_start_requested", result=result)
        return {
            "status": "starting",
            "message": "NativeShim service start requested",
            "details": result,
        }
    except NotImplementedError:
        return {
            "status": "not_implemented",
            "message": "NativeShim service control not yet implemented",
        }
    except Exception as e:
        logger.error("native_shim_start_failed", error=str(e))
        raise HTTPException(
            status_code=500,
            detail={
                "code": "SERVICE_START_FAILED",
                "message": f"Failed to start NativeShim: {str(e)}",
            },
        )


@router.post("/native-shim/stop")
async def stop_native_shim() -> dict[str, Any]:
    """
    Stop the NativeShim service.

    Note: This requires administrative privileges and may prompt for elevation.
    Active endpoints will be released.

    Returns:
        dict: Stop operation result
    """
    shim_client = get_shim_client()

    try:
        result = await shim_client.stop_service()
        logger.info("native_shim_stop_requested", result=result)
        return {
            "status": "stopping",
            "message": "NativeShim service stop requested",
            "details": result,
        }
    except NotImplementedError:
        return {
            "status": "not_implemented",
            "message": "NativeShim service control not yet implemented",
        }
    except Exception as e:
        logger.error("native_shim_stop_failed", error=str(e))
        raise HTTPException(
            status_code=500,
            detail={
                "code": "SERVICE_STOP_FAILED",
                "message": f"Failed to stop NativeShim: {str(e)}",
            },
        )


@router.get("/native-shim/endpoints", response_model=EndpointListResponse)
async def list_endpoints(
    limit: int = Query(default=100, le=1000, ge=1),
    offset: int = Query(default=0, ge=0),
) -> EndpointListResponse:
    """
    List all active NativeShim endpoints.

    Args:
        limit: Maximum number of endpoints to return
        offset: Number of endpoints to skip

    Returns:
        EndpointListResponse: List of active endpoints
    """
    instances, total = await NativeShimInstanceRepository.get_all(
        limit=limit,
        offset=offset,
    )

    items = [
        EndpointResponse(
            endpoint_id=i.id,
            profile_id=i.profile_id,
            port=i.shim_port,
            status="active",
            tls_profile_id=i.config.get("tls_profile_id") if i.config else None,
            dns_resolver_id=i.config.get("dns_resolver_id") if i.config else None,
            created_at=i.created_at,
        )
        for i in instances
    ]

    return EndpointListResponse(
        items=items,
        total=total,
    )


@router.post("/native-shim/endpoints", response_model=EndpointResponse, status_code=201)
async def allocate_endpoint(request: EndpointAllocateRequest) -> EndpointResponse:
    """
    Allocate a new proxy endpoint for a profile.

    The endpoint will be configured with the specified TLS profile and DNS resolver.

    Args:
        request: Endpoint allocation parameters

    Returns:
        EndpointResponse: Allocated endpoint details
    """
    # Validate TLS profile if specified
    if request.tls_profile_id:
        tls_profile = await TLSProfileRepository.get_by_id(request.tls_profile_id)
        if not tls_profile:
            raise HTTPException(
                status_code=404,
                detail={
                    "code": "TLS_PROFILE_NOT_FOUND",
                    "message": f"TLS profile {request.tls_profile_id} not found",
                },
            )

    # Validate DNS resolver if specified
    if request.dns_resolver_id:
        dns_resolver = await DNSResolverRepository.get_by_id(request.dns_resolver_id)
        if not dns_resolver:
            raise HTTPException(
                status_code=404,
                detail={
                    "code": "DNS_RESOLVER_NOT_FOUND",
                    "message": f"DNS resolver {request.dns_resolver_id} not found",
                },
            )

    # Check if profile already has an endpoint
    existing = await NativeShimInstanceRepository.get_by_profile_id(request.profile_id)
    if existing:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "ENDPOINT_EXISTS",
                "message": f"Profile {request.profile_id} already has an active endpoint",
                "endpoint_id": existing.id,
            },
        )

    # Check NativeShim availability
    shim_client = get_shim_client()
    available = await shim_client.check_availability()

    if not available:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "SERVICE_UNAVAILABLE",
                "message": "NativeShim service is not running. Start the service first.",
            },
        )

    # Allocate endpoint via NativeShim
    try:
        result = await shim_client.allocate_endpoint(
            profile_id=request.profile_id,
            tls_profile_id=request.tls_profile_id,
            dns_resolver_id=request.dns_resolver_id,
        )

        # Store instance in database
        config = {
            "tls_profile_id": request.tls_profile_id,
            "dns_resolver_id": request.dns_resolver_id,
            "stun_config": request.stun_config,
        }

        instance = await NativeShimInstanceRepository.create(
            profile_id=request.profile_id,
            shim_port=result["port"],
            config=config,
        )

        logger.info(
            "endpoint_allocated",
            endpoint_id=instance.id,
            profile_id=request.profile_id,
            port=instance.shim_port,
        )

        return EndpointResponse(
            endpoint_id=instance.id,
            profile_id=instance.profile_id,
            port=instance.shim_port,
            status="active",
            tls_profile_id=request.tls_profile_id,
            dns_resolver_id=request.dns_resolver_id,
            created_at=instance.created_at,
        )

    except NotImplementedError:
        raise HTTPException(
            status_code=501,
            detail={
                "code": "NOT_IMPLEMENTED",
                "message": "Endpoint allocation not yet implemented in NativeShim",
            },
        )
    except Exception as e:
        logger.error("endpoint_allocation_failed", error=str(e))
        raise HTTPException(
            status_code=500,
            detail={
                "code": "ALLOCATION_FAILED",
                "message": f"Failed to allocate endpoint: {str(e)}",
            },
        )


@router.get("/native-shim/endpoints/{profile_id}", response_model=EndpointResponse)
async def get_endpoint(profile_id: str) -> EndpointResponse:
    """
    Get the active endpoint for a profile.

    Args:
        profile_id: Profile ID

    Returns:
        EndpointResponse: Endpoint details
    """
    instance = await NativeShimInstanceRepository.get_by_profile_id(profile_id)

    if not instance:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "ENDPOINT_NOT_FOUND",
                "message": f"No active endpoint for profile {profile_id}",
            },
        )

    return EndpointResponse(
        endpoint_id=instance.id,
        profile_id=instance.profile_id,
        port=instance.shim_port,
        status="active",
        tls_profile_id=instance.config.get("tls_profile_id") if instance.config else None,
        dns_resolver_id=instance.config.get("dns_resolver_id") if instance.config else None,
        created_at=instance.created_at,
    )


@router.delete("/native-shim/endpoints/{profile_id}", status_code=204)
async def release_endpoint(profile_id: str) -> None:
    """
    Release an endpoint for a profile.

    Args:
        profile_id: Profile ID
    """
    # Get existing instance
    instance = await NativeShimInstanceRepository.get_by_profile_id(profile_id)

    if not instance:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "ENDPOINT_NOT_FOUND",
                "message": f"No active endpoint for profile {profile_id}",
            },
        )

    # Release via NativeShim
    shim_client = get_shim_client()
    try:
        await shim_client.release_endpoint(profile_id)
    except Exception as e:
        logger.warning("native_shim_release_failed", profile_id=profile_id, error=str(e))
        # Continue with cleanup even if shim call fails

    # Delete from database
    await NativeShimInstanceRepository.delete(instance.id)

    logger.info(
        "endpoint_released",
        endpoint_id=instance.id,
        profile_id=profile_id,
    )
