"""
Proxy Endpoints

Provides proxy configuration management:
- CRUD operations for proxies
- Proxy connectivity testing
"""

import asyncio
import socket
from typing import Any, Literal

import structlog
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from src.db.proxy_repository import ProxyRepository

router = APIRouter()
logger = structlog.get_logger(__name__)


# ============================================================================
# Schemas
# ============================================================================


class ProxyResponse(BaseModel):
    """Proxy response schema."""

    id: str
    name: str
    type: str
    host: str
    port: int
    username: str | None = None
    password: str | None = None
    group_name: str | None = None
    tags: list[str] | None = None
    last_tested: int | None = None
    last_test_result: str | None = None
    created_at: int
    updated_at: int


class ProxyCreate(BaseModel):
    """Request schema for creating a proxy."""

    name: str = Field(..., min_length=1, max_length=255, description="Proxy name")
    type: Literal["http", "https", "socks4", "socks5"] = Field(
        ..., description="Proxy type"
    )
    host: str = Field(..., min_length=1, description="Proxy host")
    port: int = Field(..., gt=0, lt=65536, description="Proxy port")
    username: str | None = Field(None, description="Auth username")
    password: str | None = Field(None, description="Auth password")
    group_name: str | None = Field(None, description="Group name")
    tags: list[str] | None = Field(None, description="Tags list")


class ProxyUpdate(BaseModel):
    """Request schema for updating a proxy."""

    name: str | None = Field(None, min_length=1, max_length=255)
    type: Literal["http", "https", "socks4", "socks5"] | None = None
    host: str | None = Field(None, min_length=1)
    port: int | None = Field(None, gt=0, lt=65536)
    username: str | None = None
    password: str | None = None
    group_name: str | None = None
    tags: list[str] | None = None


class ProxyListResponse(BaseModel):
    """Response for listing proxies."""

    items: list[ProxyResponse]
    total: int
    limit: int
    offset: int
    has_more: bool


class ProxyTestResponse(BaseModel):
    """Response for proxy connectivity test."""

    proxy_id: str
    success: bool
    response_time_ms: int | None = None
    error: str | None = None


# ============================================================================
# Endpoints
# ============================================================================


@router.get("/proxies", response_model=ProxyListResponse)
async def list_proxies(
    limit: int = Query(default=100, le=1000, ge=1),
    offset: int = Query(default=0, ge=0),
    type: str | None = Query(None, description="Filter by proxy type"),
    group_name: str | None = Query(None, description="Filter by group name"),
) -> ProxyListResponse:
    """
    List all proxies.

    Args:
        limit: Maximum number of proxies to return
        offset: Number of proxies to skip
        type: Filter by proxy type
        group_name: Filter by group name

    Returns:
        ProxyListResponse: Paginated list of proxies
    """
    proxies, total = await ProxyRepository.get_all(
        limit=limit,
        offset=offset,
        proxy_type=type,
        group_name=group_name,
    )

    items = [
        ProxyResponse(
            id=p.id,
            name=p.name,
            type=p.type,
            host=p.host,
            port=p.port,
            username=p.username,
            password=p.password,
            group_name=p.group_name,
            tags=p.tags,
            last_tested=p.last_tested,
            last_test_result=p.last_test_result,
            created_at=p.created_at,
            updated_at=p.updated_at,
        )
        for p in proxies
    ]

    return ProxyListResponse(
        items=items,
        total=total,
        limit=limit,
        offset=offset,
        has_more=(offset + len(items)) < total,
    )


@router.post("/proxies", response_model=ProxyResponse, status_code=201)
async def create_proxy(request: ProxyCreate) -> ProxyResponse:
    """
    Create a new proxy configuration.

    Args:
        request: Proxy creation parameters

    Returns:
        ProxyResponse: Created proxy
    """
    # Check for duplicate name
    existing = await ProxyRepository.get_by_name(request.name)
    if existing:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "DUPLICATE_NAME",
                "message": f"Proxy with name '{request.name}' already exists",
            },
        )

    proxy = await ProxyRepository.create(
        name=request.name,
        proxy_type=request.type,
        host=request.host,
        port=request.port,
        username=request.username,
        password=request.password,
        group_name=request.group_name,
        tags=request.tags,
    )

    logger.info(
        "proxy_created",
        proxy_id=proxy.id,
        name=proxy.name,
        type=proxy.type,
    )

    return ProxyResponse(
        id=proxy.id,
        name=proxy.name,
        type=proxy.type,
        host=proxy.host,
        port=proxy.port,
        username=proxy.username,
        password=proxy.password,
        group_name=proxy.group_name,
        tags=proxy.tags,
        last_tested=proxy.last_tested,
        last_test_result=proxy.last_test_result,
        created_at=proxy.created_at,
        updated_at=proxy.updated_at,
    )


@router.get("/proxies/{proxy_id}", response_model=ProxyResponse)
async def get_proxy(proxy_id: str) -> ProxyResponse:
    """
    Get a proxy by ID.

    Args:
        proxy_id: UUID of the proxy

    Returns:
        ProxyResponse: Proxy details
    """
    proxy = await ProxyRepository.get_by_id(proxy_id)

    if not proxy:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "PROXY_NOT_FOUND",
                "message": f"Proxy {proxy_id} not found",
            },
        )

    return ProxyResponse(
        id=proxy.id,
        name=proxy.name,
        type=proxy.type,
        host=proxy.host,
        port=proxy.port,
        username=proxy.username,
        password=proxy.password,
        group_name=proxy.group_name,
        tags=proxy.tags,
        last_tested=proxy.last_tested,
        last_test_result=proxy.last_test_result,
        created_at=proxy.created_at,
        updated_at=proxy.updated_at,
    )


@router.put("/proxies/{proxy_id}", response_model=ProxyResponse)
async def update_proxy(
    proxy_id: str,
    request: ProxyUpdate,
) -> ProxyResponse:
    """
    Update a proxy.

    Args:
        proxy_id: UUID of the proxy
        request: Update parameters

    Returns:
        ProxyResponse: Updated proxy
    """
    # Check proxy exists
    existing = await ProxyRepository.get_by_id(proxy_id)
    if not existing:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "PROXY_NOT_FOUND",
                "message": f"Proxy {proxy_id} not found",
            },
        )

    # Check for duplicate name if name is being updated
    if request.name and request.name != existing.name:
        name_check = await ProxyRepository.get_by_name(request.name)
        if name_check:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "DUPLICATE_NAME",
                    "message": f"Proxy with name '{request.name}' already exists",
                },
            )

    proxy = await ProxyRepository.update(
        proxy_id=proxy_id,
        name=request.name,
        proxy_type=request.type,
        host=request.host,
        port=request.port,
        username=request.username,
        password=request.password,
        group_name=request.group_name,
        tags=request.tags,
    )

    if not proxy:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "PROXY_NOT_FOUND",
                "message": f"Proxy {proxy_id} not found",
            },
        )

    logger.info("proxy_updated", proxy_id=proxy_id)

    return ProxyResponse(
        id=proxy.id,
        name=proxy.name,
        type=proxy.type,
        host=proxy.host,
        port=proxy.port,
        username=proxy.username,
        password=proxy.password,
        group_name=proxy.group_name,
        tags=proxy.tags,
        last_tested=proxy.last_tested,
        last_test_result=proxy.last_test_result,
        created_at=proxy.created_at,
        updated_at=proxy.updated_at,
    )


@router.delete("/proxies/{proxy_id}", status_code=204)
async def delete_proxy(proxy_id: str) -> None:
    """
    Delete a proxy.

    Args:
        proxy_id: UUID of the proxy to delete
    """
    deleted = await ProxyRepository.delete(proxy_id)

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "PROXY_NOT_FOUND",
                "message": f"Proxy {proxy_id} not found",
            },
        )

    logger.info("proxy_deleted", proxy_id=proxy_id)


@router.post("/proxies/{proxy_id}/test", response_model=ProxyTestResponse)
async def test_proxy(proxy_id: str) -> ProxyTestResponse:
    """
    Test proxy connectivity.

    Performs a basic TCP connection test to verify the proxy is reachable.

    Args:
        proxy_id: UUID of the proxy to test

    Returns:
        ProxyTestResponse: Test results including response time
    """
    proxy = await ProxyRepository.get_by_id(proxy_id)
    if not proxy:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "PROXY_NOT_FOUND",
                "message": f"Proxy {proxy_id} not found",
            },
        )

    # Test TCP connection
    try:
        start_time = asyncio.get_event_loop().time()

        # Create socket connection test
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(10)  # 10 second timeout

        try:
            sock.connect((proxy.host, proxy.port))
            sock.close()

            end_time = asyncio.get_event_loop().time()
            response_time_ms = int((end_time - start_time) * 1000)

            # Update test result in database
            await ProxyRepository.update_test_result(
                proxy_id=proxy_id,
                test_result="success",
            )

            logger.info(
                "proxy_test_success",
                proxy_id=proxy_id,
                response_time_ms=response_time_ms,
            )

            return ProxyTestResponse(
                proxy_id=proxy_id,
                success=True,
                response_time_ms=response_time_ms,
            )

        except (socket.timeout, socket.error) as e:
            sock.close()

            # Update test result in database
            await ProxyRepository.update_test_result(
                proxy_id=proxy_id,
                test_result=f"failed: {str(e)}",
            )

            logger.warning(
                "proxy_test_failed",
                proxy_id=proxy_id,
                error=str(e),
            )

            return ProxyTestResponse(
                proxy_id=proxy_id,
                success=False,
                error=str(e),
            )

    except Exception as e:
        logger.error(
            "proxy_test_error",
            proxy_id=proxy_id,
            error=str(e),
        )

        return ProxyTestResponse(
            proxy_id=proxy_id,
            success=False,
            error=str(e),
        )
