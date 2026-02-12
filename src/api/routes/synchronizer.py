"""
Synchronizer API Endpoints

Provides multi-profile synchronization functionality:
- Create/manage sync sessions
- Start/stop synchronization
- Mirror input between profiles
"""

import structlog
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from src.db.synchronizer_repository import SynchronizerRepository
from src.services.synchronizer import (
    get_synchronizer,
    SessionNotFoundError,
    ProfileNotRunningError,
    SessionAlreadyActiveError,
)

router = APIRouter()
logger = structlog.get_logger(__name__)


# ============================================================================
# Schemas
# ============================================================================


class SynchronizerSessionResponse(BaseModel):
    """Synchronizer session response schema."""

    id: str
    name: str
    master_profile_id: str
    follower_profile_ids: list[str]
    mirror_mouse: bool
    mirror_keyboard: bool
    mirror_scroll: bool
    mirror_navigation: bool
    delay_variance_ms: int
    status: str
    last_active_at: int | None = None
    created_at: int


class SessionCreate(BaseModel):
    """Request schema for creating a session."""

    name: str = Field(..., min_length=1, max_length=255, description="Session name")
    master_profile_id: str = Field(..., description="Profile ID that drives input")
    follower_profile_ids: list[str] = Field(
        ..., min_length=1, description="Profile IDs that mirror input"
    )
    mirror_mouse: bool = Field(True, description="Mirror mouse events")
    mirror_keyboard: bool = Field(True, description="Mirror keyboard events")
    mirror_scroll: bool = Field(True, description="Mirror scroll events")
    mirror_navigation: bool = Field(True, description="Mirror URL navigation")
    delay_variance_ms: int = Field(
        100, ge=0, le=1000, description="Random delay variance in ms"
    )


class SessionUpdate(BaseModel):
    """Request schema for updating a session."""

    name: str | None = Field(None, min_length=1, max_length=255)
    follower_profile_ids: list[str] | None = None
    mirror_mouse: bool | None = None
    mirror_keyboard: bool | None = None
    mirror_scroll: bool | None = None
    mirror_navigation: bool | None = None
    delay_variance_ms: int | None = Field(None, ge=0, le=1000)


class SessionListResponse(BaseModel):
    """Response for listing sessions."""

    items: list[SynchronizerSessionResponse]
    total: int
    limit: int
    offset: int
    has_more: bool


# ============================================================================
# Endpoints
# ============================================================================


@router.get("/synchronizer/sessions", response_model=SessionListResponse)
async def list_sessions(
    limit: int = Query(default=100, le=1000, ge=1),
    offset: int = Query(default=0, ge=0),
    status: str | None = Query(None, description="Filter by status"),
) -> SessionListResponse:
    """
    List all synchronizer sessions.

    Args:
        limit: Maximum number of sessions to return
        offset: Number of sessions to skip
        status: Filter by status (inactive, active, paused)

    Returns:
        Paginated list of sessions
    """
    sessions, total = await SynchronizerRepository.get_all(
        limit=limit,
        offset=offset,
        status=status,
    )

    items = [
        SynchronizerSessionResponse(
            id=s.id,
            name=s.name,
            master_profile_id=s.master_profile_id,
            follower_profile_ids=s.follower_profile_ids,
            mirror_mouse=s.mirror_mouse,
            mirror_keyboard=s.mirror_keyboard,
            mirror_scroll=s.mirror_scroll,
            mirror_navigation=s.mirror_navigation,
            delay_variance_ms=s.delay_variance_ms,
            status=s.status,
            last_active_at=s.last_active_at,
            created_at=s.created_at,
        )
        for s in sessions
    ]

    return SessionListResponse(
        items=items,
        total=total,
        limit=limit,
        offset=offset,
        has_more=(offset + len(items)) < total,
    )


@router.post("/synchronizer/sessions", response_model=SynchronizerSessionResponse, status_code=201)
async def create_session(request: SessionCreate) -> SynchronizerSessionResponse:
    """
    Create a new synchronizer session.

    Args:
        request: Session creation parameters

    Returns:
        Created session
    """
    # Validate master is not in followers
    if request.master_profile_id in request.follower_profile_ids:
        raise HTTPException(
            status_code=400,
            detail={
                "code": "INVALID_CONFIG",
                "message": "Master profile cannot be a follower",
            },
        )

    session = await SynchronizerRepository.create(
        name=request.name,
        master_profile_id=request.master_profile_id,
        follower_profile_ids=request.follower_profile_ids,
        mirror_mouse=request.mirror_mouse,
        mirror_keyboard=request.mirror_keyboard,
        mirror_scroll=request.mirror_scroll,
        mirror_navigation=request.mirror_navigation,
        delay_variance_ms=request.delay_variance_ms,
    )

    logger.info(
        "synchronizer_session_created_via_api",
        session_id=session.id,
        master=session.master_profile_id,
        followers=len(session.follower_profile_ids),
    )

    return SynchronizerSessionResponse(
        id=session.id,
        name=session.name,
        master_profile_id=session.master_profile_id,
        follower_profile_ids=session.follower_profile_ids,
        mirror_mouse=session.mirror_mouse,
        mirror_keyboard=session.mirror_keyboard,
        mirror_scroll=session.mirror_scroll,
        mirror_navigation=session.mirror_navigation,
        delay_variance_ms=session.delay_variance_ms,
        status=session.status,
        last_active_at=session.last_active_at,
        created_at=session.created_at,
    )


@router.get("/synchronizer/sessions/{session_id}", response_model=SynchronizerSessionResponse)
async def get_session(session_id: str) -> SynchronizerSessionResponse:
    """
    Get a synchronizer session by ID.

    Args:
        session_id: Session UUID

    Returns:
        Session details
    """
    session = await SynchronizerRepository.get_by_id(session_id)

    if not session:
        raise HTTPException(
            status_code=404,
            detail={"code": "SESSION_NOT_FOUND", "message": f"Session {session_id} not found"},
        )

    return SynchronizerSessionResponse(
        id=session.id,
        name=session.name,
        master_profile_id=session.master_profile_id,
        follower_profile_ids=session.follower_profile_ids,
        mirror_mouse=session.mirror_mouse,
        mirror_keyboard=session.mirror_keyboard,
        mirror_scroll=session.mirror_scroll,
        mirror_navigation=session.mirror_navigation,
        delay_variance_ms=session.delay_variance_ms,
        status=session.status,
        last_active_at=session.last_active_at,
        created_at=session.created_at,
    )


@router.put("/synchronizer/sessions/{session_id}", response_model=SynchronizerSessionResponse)
async def update_session(
    session_id: str,
    request: SessionUpdate,
) -> SynchronizerSessionResponse:
    """
    Update a synchronizer session.

    Note: Cannot update while session is active. Stop the session first.

    Args:
        session_id: Session UUID
        request: Update parameters

    Returns:
        Updated session
    """
    existing = await SynchronizerRepository.get_by_id(session_id)
    if not existing:
        raise HTTPException(
            status_code=404,
            detail={"code": "SESSION_NOT_FOUND", "message": f"Session {session_id} not found"},
        )

    # Check if active
    if existing.status == "active":
        raise HTTPException(
            status_code=400,
            detail={"code": "SESSION_ACTIVE", "message": "Cannot update active session. Stop it first."},
        )

    session = await SynchronizerRepository.update(
        session_id=session_id,
        name=request.name,
        follower_profile_ids=request.follower_profile_ids,
        mirror_mouse=request.mirror_mouse,
        mirror_keyboard=request.mirror_keyboard,
        mirror_scroll=request.mirror_scroll,
        mirror_navigation=request.mirror_navigation,
        delay_variance_ms=request.delay_variance_ms,
    )

    if not session:
        raise HTTPException(
            status_code=404,
            detail={"code": "SESSION_NOT_FOUND", "message": f"Session {session_id} not found"},
        )

    logger.info("synchronizer_session_updated_via_api", session_id=session_id)

    return SynchronizerSessionResponse(
        id=session.id,
        name=session.name,
        master_profile_id=session.master_profile_id,
        follower_profile_ids=session.follower_profile_ids,
        mirror_mouse=session.mirror_mouse,
        mirror_keyboard=session.mirror_keyboard,
        mirror_scroll=session.mirror_scroll,
        mirror_navigation=session.mirror_navigation,
        delay_variance_ms=session.delay_variance_ms,
        status=session.status,
        last_active_at=session.last_active_at,
        created_at=session.created_at,
    )


@router.delete("/synchronizer/sessions/{session_id}", status_code=204)
async def delete_session(session_id: str) -> None:
    """
    Delete a synchronizer session.

    Note: Will stop the session if active.

    Args:
        session_id: Session UUID
    """
    # Stop if active
    synchronizer = get_synchronizer()
    if synchronizer.is_session_active(session_id):
        await synchronizer.stop_session(session_id)

    deleted = await SynchronizerRepository.delete(session_id)

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail={"code": "SESSION_NOT_FOUND", "message": f"Session {session_id} not found"},
        )

    logger.info("synchronizer_session_deleted_via_api", session_id=session_id)


@router.post("/synchronizer/sessions/{session_id}/start", status_code=200)
async def start_session(session_id: str) -> dict[str, str]:
    """
    Start synchronization for a session.

    All profiles (master and followers) must be running.

    Args:
        session_id: Session UUID

    Returns:
        Success message
    """
    try:
        synchronizer = get_synchronizer()
        await synchronizer.start_session(session_id)

        logger.info("synchronizer_started_via_api", session_id=session_id)

        return {"message": "Synchronization started"}

    except SessionNotFoundError:
        raise HTTPException(
            status_code=404,
            detail={"code": "SESSION_NOT_FOUND", "message": f"Session {session_id} not found"},
        )
    except ProfileNotRunningError as e:
        raise HTTPException(
            status_code=400,
            detail={"code": "PROFILE_NOT_RUNNING", "message": str(e)},
        )
    except SessionAlreadyActiveError:
        raise HTTPException(
            status_code=409,
            detail={"code": "SESSION_ALREADY_ACTIVE", "message": "Session is already active"},
        )


@router.post("/synchronizer/sessions/{session_id}/stop", status_code=200)
async def stop_session(session_id: str) -> dict[str, str]:
    """
    Stop synchronization for a session.

    Args:
        session_id: Session UUID

    Returns:
        Success message
    """
    synchronizer = get_synchronizer()
    stopped = await synchronizer.stop_session(session_id)

    if not stopped:
        # Check if session exists
        session = await SynchronizerRepository.get_by_id(session_id)
        if not session:
            raise HTTPException(
                status_code=404,
                detail={"code": "SESSION_NOT_FOUND", "message": f"Session {session_id} not found"},
            )
        else:
            raise HTTPException(
                status_code=400,
                detail={"code": "SESSION_NOT_ACTIVE", "message": "Session is not currently active"},
            )

    logger.info("synchronizer_stopped_via_api", session_id=session_id)

    return {"message": "Synchronization stopped"}


@router.get("/synchronizer/active")
async def get_active_sessions() -> dict[str, list[str]]:
    """
    Get list of currently active session IDs.

    Returns:
        List of active session IDs
    """
    synchronizer = get_synchronizer()
    active_ids = synchronizer.get_active_session_ids()

    return {"active_sessions": active_ids}
