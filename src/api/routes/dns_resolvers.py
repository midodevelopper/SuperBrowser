"""
DNS Resolver Endpoints

Provides DNS resolver configuration management:
- CRUD operations for DNS resolvers
- DNS resolution testing

Implementation: M4 milestone
"""

from typing import Any

import structlog
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from src.db.dns_resolver_repository import DNSResolverRepository
from src.native_client.shim_client import get_shim_client

router = APIRouter()
logger = structlog.get_logger(__name__)


# ============================================================================
# Schemas
# ============================================================================


class DNSResolverResponse(BaseModel):
    """DNS resolver response schema."""

    id: str
    name: str
    resolver_config: dict[str, Any] | None = None
    created_at: int


class DNSResolverCreate(BaseModel):
    """Request schema for creating a DNS resolver."""

    name: str = Field(..., min_length=1, max_length=255, description="Resolver name")
    resolver_config: dict[str, Any] | None = Field(
        None,
        description="Resolver configuration",
        json_schema_extra={
            "example": {
                "type": "doh",
                "servers": ["https://cloudflare-dns.com/dns-query"],
                "bootstrap": ["1.1.1.1", "1.0.0.1"],
                "options": {
                    "validate_dnssec": True,
                    "timeout_ms": 5000,
                },
            }
        },
    )


class DNSResolverUpdate(BaseModel):
    """Request schema for updating a DNS resolver."""

    name: str | None = Field(None, min_length=1, max_length=255)
    resolver_config: dict[str, Any] | None = None


class DNSResolverListResponse(BaseModel):
    """Response for listing DNS resolvers."""

    items: list[DNSResolverResponse]
    total: int
    limit: int
    offset: int
    has_more: bool


class DNSTestRequest(BaseModel):
    """Request for DNS resolution testing."""

    domain: str = Field(
        default="example.com",
        description="Domain to resolve",
    )
    record_type: str = Field(
        default="A",
        description="DNS record type (A, AAAA, MX, TXT, etc.)",
    )


class DNSTestResponse(BaseModel):
    """Response for DNS resolution testing."""

    resolver_id: str
    domain: str
    record_type: str
    resolved: bool
    results: list[str] | None = None
    response_time_ms: int | None = None
    error: str | None = None


# ============================================================================
# Preset Resolvers
# ============================================================================


PRESET_RESOLVERS = {
    "cloudflare-doh": {
        "name": "Cloudflare DoH",
        "description": "Cloudflare DNS over HTTPS",
        "config": {
            "type": "doh",
            "servers": ["https://cloudflare-dns.com/dns-query"],
            "bootstrap": ["1.1.1.1", "1.0.0.1"],
        },
    },
    "google-doh": {
        "name": "Google DoH",
        "description": "Google DNS over HTTPS",
        "config": {
            "type": "doh",
            "servers": ["https://dns.google/dns-query"],
            "bootstrap": ["8.8.8.8", "8.8.4.4"],
        },
    },
    "quad9-doh": {
        "name": "Quad9 DoH",
        "description": "Quad9 DNS over HTTPS with malware blocking",
        "config": {
            "type": "doh",
            "servers": ["https://dns.quad9.net/dns-query"],
            "bootstrap": ["9.9.9.9", "149.112.112.112"],
        },
    },
    "nextdns-doh": {
        "name": "NextDNS DoH",
        "description": "NextDNS DNS over HTTPS (requires configuration ID)",
        "config": {
            "type": "doh",
            "servers": ["https://dns.nextdns.io"],
            "bootstrap": ["45.90.28.0", "45.90.30.0"],
        },
    },
}


# ============================================================================
# Endpoints
# ============================================================================


@router.get("/dns-resolvers", response_model=DNSResolverListResponse)
async def list_dns_resolvers(
    limit: int = Query(default=100, le=1000, ge=1),
    offset: int = Query(default=0, ge=0),
) -> DNSResolverListResponse:
    """
    List all DNS resolvers.

    Args:
        limit: Maximum number of resolvers to return
        offset: Number of resolvers to skip

    Returns:
        DNSResolverListResponse: Paginated list of DNS resolvers
    """
    resolvers, total = await DNSResolverRepository.get_all(
        limit=limit,
        offset=offset,
    )

    items = [
        DNSResolverResponse(
            id=r.id,
            name=r.name,
            resolver_config=r.resolver_config,
            created_at=r.created_at,
        )
        for r in resolvers
    ]

    return DNSResolverListResponse(
        items=items,
        total=total,
        limit=limit,
        offset=offset,
        has_more=(offset + len(items)) < total,
    )


@router.post("/dns-resolvers", response_model=DNSResolverResponse, status_code=201)
async def create_dns_resolver(request: DNSResolverCreate) -> DNSResolverResponse:
    """
    Create a new DNS resolver configuration.

    Args:
        request: DNS resolver creation parameters

    Returns:
        DNSResolverResponse: Created DNS resolver
    """
    # Check for duplicate name
    existing = await DNSResolverRepository.get_by_name(request.name)
    if existing:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "DUPLICATE_NAME",
                "message": f"DNS resolver with name '{request.name}' already exists",
            },
        )

    resolver = await DNSResolverRepository.create(
        name=request.name,
        resolver_config=request.resolver_config,
    )

    logger.info(
        "dns_resolver_created",
        resolver_id=resolver.id,
        name=resolver.name,
    )

    return DNSResolverResponse(
        id=resolver.id,
        name=resolver.name,
        resolver_config=resolver.resolver_config,
        created_at=resolver.created_at,
    )


@router.get("/dns-resolvers/presets")
async def list_dns_presets() -> dict[str, Any]:
    """
    List available DNS resolver presets.

    Returns:
        dict: Available preset resolvers with their configurations
    """
    return {
        "presets": [
            {
                "id": preset_id,
                "name": preset["name"],
                "description": preset["description"],
                "config": preset["config"],
            }
            for preset_id, preset in PRESET_RESOLVERS.items()
        ]
    }


@router.post("/dns-resolvers/from-preset", response_model=DNSResolverResponse, status_code=201)
async def create_from_preset(
    preset_id: str = Query(..., description="Preset ID to create from"),
    name: str | None = Query(None, description="Custom name (uses preset name if not provided)"),
) -> DNSResolverResponse:
    """
    Create a DNS resolver from a preset configuration.

    Args:
        preset_id: ID of the preset to use
        name: Optional custom name

    Returns:
        DNSResolverResponse: Created DNS resolver
    """
    preset = PRESET_RESOLVERS.get(preset_id)
    if not preset:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "PRESET_NOT_FOUND",
                "message": f"DNS preset '{preset_id}' not found. Available: {list(PRESET_RESOLVERS.keys())}",
            },
        )

    resolver_name = name or preset["name"]

    # Check for duplicate name
    existing = await DNSResolverRepository.get_by_name(resolver_name)
    if existing:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "DUPLICATE_NAME",
                "message": f"DNS resolver with name '{resolver_name}' already exists",
            },
        )

    resolver = await DNSResolverRepository.create(
        name=resolver_name,
        resolver_config=preset["config"],
    )

    logger.info(
        "dns_resolver_created_from_preset",
        resolver_id=resolver.id,
        preset_id=preset_id,
    )

    return DNSResolverResponse(
        id=resolver.id,
        name=resolver.name,
        resolver_config=resolver.resolver_config,
        created_at=resolver.created_at,
    )


@router.get("/dns-resolvers/{resolver_id}", response_model=DNSResolverResponse)
async def get_dns_resolver(resolver_id: str) -> DNSResolverResponse:
    """
    Get a DNS resolver by ID.

    Args:
        resolver_id: UUID of the DNS resolver

    Returns:
        DNSResolverResponse: DNS resolver details
    """
    resolver = await DNSResolverRepository.get_by_id(resolver_id)

    if not resolver:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "DNS_RESOLVER_NOT_FOUND",
                "message": f"DNS resolver {resolver_id} not found",
            },
        )

    return DNSResolverResponse(
        id=resolver.id,
        name=resolver.name,
        resolver_config=resolver.resolver_config,
        created_at=resolver.created_at,
    )


@router.put("/dns-resolvers/{resolver_id}", response_model=DNSResolverResponse)
async def update_dns_resolver(
    resolver_id: str,
    request: DNSResolverUpdate,
) -> DNSResolverResponse:
    """
    Update a DNS resolver.

    Args:
        resolver_id: UUID of the DNS resolver
        request: Update parameters

    Returns:
        DNSResolverResponse: Updated DNS resolver
    """
    # Check resolver exists
    existing = await DNSResolverRepository.get_by_id(resolver_id)
    if not existing:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "DNS_RESOLVER_NOT_FOUND",
                "message": f"DNS resolver {resolver_id} not found",
            },
        )

    # Check for duplicate name if name is being updated
    if request.name and request.name != existing.name:
        name_check = await DNSResolverRepository.get_by_name(request.name)
        if name_check:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "DUPLICATE_NAME",
                    "message": f"DNS resolver with name '{request.name}' already exists",
                },
            )

    resolver = await DNSResolverRepository.update(
        resolver_id=resolver_id,
        name=request.name,
        resolver_config=request.resolver_config,
    )

    if not resolver:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "DNS_RESOLVER_NOT_FOUND",
                "message": f"DNS resolver {resolver_id} not found",
            },
        )

    logger.info("dns_resolver_updated", resolver_id=resolver_id)

    return DNSResolverResponse(
        id=resolver.id,
        name=resolver.name,
        resolver_config=resolver.resolver_config,
        created_at=resolver.created_at,
    )


@router.delete("/dns-resolvers/{resolver_id}", status_code=204)
async def delete_dns_resolver(resolver_id: str) -> None:
    """
    Delete a DNS resolver.

    Args:
        resolver_id: UUID of the DNS resolver to delete
    """
    deleted = await DNSResolverRepository.delete(resolver_id)

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "DNS_RESOLVER_NOT_FOUND",
                "message": f"DNS resolver {resolver_id} not found",
            },
        )

    logger.info("dns_resolver_deleted", resolver_id=resolver_id)


@router.post("/dns-resolvers/{resolver_id}/test", response_model=DNSTestResponse)
async def test_dns_resolver(
    resolver_id: str,
    request: DNSTestRequest,
) -> DNSTestResponse:
    """
    Test a DNS resolver by performing a resolution.

    This endpoint requires the NativeShim service to be running.

    Args:
        resolver_id: UUID of the DNS resolver to test
        request: Test parameters

    Returns:
        DNSTestResponse: Test results including resolved addresses
    """
    # Get resolver
    resolver = await DNSResolverRepository.get_by_id(resolver_id)
    if not resolver:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "DNS_RESOLVER_NOT_FOUND",
                "message": f"DNS resolver {resolver_id} not found",
            },
        )

    # Check NativeShim availability
    shim_client = get_shim_client()
    available = await shim_client.check_availability()

    if not available:
        return DNSTestResponse(
            resolver_id=resolver_id,
            domain=request.domain,
            record_type=request.record_type,
            resolved=False,
            error="NativeShim service is not running. Start the service to test DNS resolvers.",
        )

    # Test via NativeShim
    try:
        result = await shim_client.test_dns_resolver(
            dns_resolver_id=resolver_id,
            domain=request.domain,
            record_type=request.record_type,
        )

        return DNSTestResponse(
            resolver_id=resolver_id,
            domain=request.domain,
            record_type=request.record_type,
            resolved=result.get("resolved", False),
            results=result.get("results"),
            response_time_ms=result.get("response_time_ms"),
        )

    except NotImplementedError:
        return DNSTestResponse(
            resolver_id=resolver_id,
            domain=request.domain,
            record_type=request.record_type,
            resolved=False,
            error="DNS testing not yet implemented in NativeShim",
        )
    except Exception as e:
        logger.error("dns_resolver_test_failed", resolver_id=resolver_id, error=str(e))
        return DNSTestResponse(
            resolver_id=resolver_id,
            domain=request.domain,
            record_type=request.record_type,
            resolved=False,
            error=str(e),
        )
