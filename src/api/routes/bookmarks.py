"""
Bookmarks Management Endpoints

Provides CRUD operations for bookmarks:
- Create, read, update, delete bookmarks
- List bookmarks by profile
- Bulk operations

Implementation: M2 milestone
"""

from typing import Any

import structlog
from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field

from src.db.bookmark_repository import BookmarkRepository
from src.db.profile_repository import ProfileRepository
from src.services.profile_data import ProfileDataService

logger = structlog.get_logger(__name__)
router = APIRouter()


# ============================================================================
# Schemas
# ============================================================================


class BookmarkCreateRequest(BaseModel):
    """Request for creating a bookmark."""

    name: str = Field(..., min_length=1, max_length=500, description="Bookmark name")
    url: str = Field(..., description="Bookmark URL")
    folder: str | None = Field(None, description="Folder path")
    position: int = Field(0, description="Sort position")
    icon_url: str | None = Field(None, description="Favicon URL")


class BookmarkUpdateRequest(BaseModel):
    """Request for updating a bookmark."""

    name: str | None = Field(None, min_length=1, max_length=500)
    url: str | None = None
    folder: str | None = None
    position: int | None = None
    icon_url: str | None = None


class BookmarkResponse(BaseModel):
    """Response for bookmark operations."""

    id: str
    profile_id: str
    name: str
    url: str
    folder: str | None = None
    position: int = 0
    icon_url: str | None = None
    created_at: int
    updated_at: int


class PaginatedBookmarks(BaseModel):
    """Paginated list of bookmarks."""

    items: list[BookmarkResponse]
    total: int
    limit: int
    offset: int
    has_more: bool


class BulkBookmarkRequest(BaseModel):
    """Request for bulk bookmark operations."""

    bookmarks: list[BookmarkCreateRequest]


class BulkBookmarkResponse(BaseModel):
    """Response for bulk bookmark operations."""

    created: int
    failed: int
    errors: list[str] = []


# ============================================================================
# List Bookmarks
# ============================================================================


@router.get("/profiles/{profile_id}/bookmarks", response_model=PaginatedBookmarks)
async def list_bookmarks(
    profile_id: str,
    folder: str | None = Query(None, description="Filter by folder"),
    limit: int = Query(default=100, le=1000, ge=1),
    offset: int = Query(default=0, ge=0),
) -> PaginatedBookmarks:
    """
    List all bookmarks for a profile.

    Args:
        profile_id: UUID of the profile
        folder: Optional folder filter (empty string for root)
        limit: Maximum items to return
        offset: Number of items to skip

    Returns:
        PaginatedBookmarks: Paginated list of bookmarks
    """
    # Verify profile exists
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    bookmarks, total = await BookmarkRepository.get_by_profile(
        profile_id=profile_id,
        folder=folder,
        limit=limit,
        offset=offset,
    )

    items = [
        BookmarkResponse(
            id=b.id,
            profile_id=b.profile_id,
            name=b.name,
            url=b.url,
            folder=b.folder,
            position=b.position,
            icon_url=b.icon_url,
            created_at=b.created_at,
            updated_at=b.updated_at,
        )
        for b in bookmarks
    ]

    return PaginatedBookmarks(
        items=items,
        total=total,
        limit=limit,
        offset=offset,
        has_more=offset + len(items) < total,
    )


# ============================================================================
# Get Folders
# ============================================================================


@router.get("/profiles/{profile_id}/bookmarks/folders")
async def get_bookmark_folders(profile_id: str) -> list[str]:
    """
    Get all bookmark folders for a profile.

    Args:
        profile_id: UUID of the profile

    Returns:
        List of folder names
    """
    # Verify profile exists
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    return await BookmarkRepository.get_folders(profile_id)


# ============================================================================
# Create Bookmark
# ============================================================================


@router.post("/profiles/{profile_id}/bookmarks", response_model=BookmarkResponse, status_code=201)
async def create_bookmark(
    profile_id: str,
    request: BookmarkCreateRequest,
) -> BookmarkResponse:
    """
    Create a new bookmark.

    Args:
        profile_id: UUID of the profile
        request: Bookmark creation parameters

    Returns:
        BookmarkResponse: Created bookmark details
    """
    # Verify profile exists
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    bookmark = await BookmarkRepository.create(
        profile_id=profile_id,
        name=request.name,
        url=request.url,
        folder=request.folder,
        position=request.position,
        icon_url=request.icon_url,
    )

    return BookmarkResponse(
        id=bookmark.id,
        profile_id=bookmark.profile_id,
        name=bookmark.name,
        url=bookmark.url,
        folder=bookmark.folder,
        position=bookmark.position,
        icon_url=bookmark.icon_url,
        created_at=bookmark.created_at,
        updated_at=bookmark.updated_at,
    )


# ============================================================================
# Get Bookmark
# ============================================================================


@router.get("/profiles/{profile_id}/bookmarks/{bookmark_id}", response_model=BookmarkResponse)
async def get_bookmark(
    profile_id: str,
    bookmark_id: str,
) -> BookmarkResponse:
    """
    Get a bookmark by ID.

    Args:
        profile_id: UUID of the profile
        bookmark_id: UUID of the bookmark

    Returns:
        BookmarkResponse: Bookmark details
    """
    bookmark = await BookmarkRepository.get_by_id(bookmark_id)

    if not bookmark or bookmark.profile_id != profile_id:
        raise HTTPException(
            status_code=404,
            detail={"code": "BOOKMARK_NOT_FOUND", "message": f"Bookmark {bookmark_id} not found"},
        )

    return BookmarkResponse(
        id=bookmark.id,
        profile_id=bookmark.profile_id,
        name=bookmark.name,
        url=bookmark.url,
        folder=bookmark.folder,
        position=bookmark.position,
        icon_url=bookmark.icon_url,
        created_at=bookmark.created_at,
        updated_at=bookmark.updated_at,
    )


# ============================================================================
# Update Bookmark
# ============================================================================


@router.put("/profiles/{profile_id}/bookmarks/{bookmark_id}", response_model=BookmarkResponse)
async def update_bookmark(
    profile_id: str,
    bookmark_id: str,
    request: BookmarkUpdateRequest,
) -> BookmarkResponse:
    """
    Update a bookmark.

    Args:
        profile_id: UUID of the profile
        bookmark_id: UUID of the bookmark
        request: Update parameters

    Returns:
        BookmarkResponse: Updated bookmark details
    """
    # Get existing bookmark
    existing = await BookmarkRepository.get_by_id(bookmark_id)
    if not existing or existing.profile_id != profile_id:
        raise HTTPException(
            status_code=404,
            detail={"code": "BOOKMARK_NOT_FOUND", "message": f"Bookmark {bookmark_id} not found"},
        )

    bookmark = await BookmarkRepository.update(
        bookmark_id=bookmark_id,
        name=request.name,
        url=request.url,
        folder=request.folder,
        position=request.position,
        icon_url=request.icon_url,
    )

    if not bookmark:
        raise HTTPException(
            status_code=500,
            detail={"code": "UPDATE_FAILED", "message": "Failed to update bookmark"},
        )

    return BookmarkResponse(
        id=bookmark.id,
        profile_id=bookmark.profile_id,
        name=bookmark.name,
        url=bookmark.url,
        folder=bookmark.folder,
        position=bookmark.position,
        icon_url=bookmark.icon_url,
        created_at=bookmark.created_at,
        updated_at=bookmark.updated_at,
    )


# ============================================================================
# Delete Bookmark
# ============================================================================


@router.delete("/profiles/{profile_id}/bookmarks/{bookmark_id}", status_code=204)
async def delete_bookmark(
    profile_id: str,
    bookmark_id: str,
) -> None:
    """
    Delete a bookmark.

    Args:
        profile_id: UUID of the profile
        bookmark_id: UUID of the bookmark
    """
    # Verify bookmark exists and belongs to profile
    existing = await BookmarkRepository.get_by_id(bookmark_id)
    if not existing or existing.profile_id != profile_id:
        raise HTTPException(
            status_code=404,
            detail={"code": "BOOKMARK_NOT_FOUND", "message": f"Bookmark {bookmark_id} not found"},
        )

    deleted = await BookmarkRepository.delete(bookmark_id)
    if not deleted:
        raise HTTPException(
            status_code=500,
            detail={"code": "DELETE_FAILED", "message": "Failed to delete bookmark"},
        )


# ============================================================================
# Bulk Create Bookmarks
# ============================================================================


@router.post("/profiles/{profile_id}/bookmarks/bulk", response_model=BulkBookmarkResponse, status_code=201)
async def bulk_create_bookmarks(
    profile_id: str,
    request: BulkBookmarkRequest,
) -> BulkBookmarkResponse:
    """
    Bulk create bookmarks.

    Args:
        profile_id: UUID of the profile
        request: List of bookmarks to create

    Returns:
        BulkBookmarkResponse: Creation statistics
    """
    # Verify profile exists
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    bookmarks_data = [
        {
            "name": b.name,
            "url": b.url,
            "folder": b.folder,
            "position": b.position,
            "icon_url": b.icon_url,
        }
        for b in request.bookmarks
    ]

    try:
        created = await BookmarkRepository.bulk_create(profile_id, bookmarks_data)
        return BulkBookmarkResponse(
            created=len(created),
            failed=0,
            errors=[],
        )
    except Exception as e:
        logger.error("bulk_create_bookmarks_failed", error=str(e))
        return BulkBookmarkResponse(
            created=0,
            failed=len(request.bookmarks),
            errors=[str(e)],
        )


# ============================================================================
# Delete All Bookmarks
# ============================================================================


@router.delete("/profiles/{profile_id}/bookmarks", status_code=200)
async def delete_all_bookmarks(profile_id: str) -> dict[str, int]:
    """
    Delete all bookmarks for a profile.

    Args:
        profile_id: UUID of the profile

    Returns:
        dict: Number of deleted bookmarks
    """
    # Verify profile exists
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    deleted_count = await BookmarkRepository.delete_by_profile(profile_id)

    return {"deleted": deleted_count}


# ============================================================================
# Chrome Bookmarks (Direct Browser Sync)
# ============================================================================


class ChromeBookmarkResponse(BaseModel):
    """Response for Chrome bookmark operations."""

    id: str | None = None
    name: str
    url: str
    folder: str | None = None
    date_added: str | None = None


class ChromeBookmarkSyncResponse(BaseModel):
    """Response for Chrome bookmark sync."""

    synced: int
    failed: int
    errors: list[str] = []


@router.get("/profiles/{profile_id}/chrome-bookmarks", response_model=list[ChromeBookmarkResponse])
async def get_chrome_bookmarks(profile_id: str) -> list[ChromeBookmarkResponse]:
    """
    Get bookmarks directly from Chrome's bookmarks file.

    This reads the browser's actual bookmarks, not the SuperBrowser database.
    Works whether the browser is running or stopped.

    Args:
        profile_id: UUID of the profile

    Returns:
        List of Chrome bookmarks
    """
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    bookmarks = ProfileDataService.list_chrome_bookmarks(profile.user_data_dir)

    return [
        ChromeBookmarkResponse(
            id=b.get("id"),
            name=b.get("name", ""),
            url=b.get("url", ""),
            folder=b.get("folder"),
            date_added=b.get("date_added"),
        )
        for b in bookmarks
    ]


@router.post("/profiles/{profile_id}/chrome-bookmarks", response_model=ChromeBookmarkResponse, status_code=201)
async def add_chrome_bookmark(
    profile_id: str,
    request: BookmarkCreateRequest,
) -> ChromeBookmarkResponse:
    """
    Add a bookmark directly to Chrome's bookmarks file.

    This adds the bookmark to the browser's actual bookmarks, visible in the bookmark bar.
    Works whether the browser is running or stopped.

    Args:
        profile_id: UUID of the profile
        request: Bookmark details

    Returns:
        Created bookmark
    """
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    result = ProfileDataService.add_bookmark_to_chrome(
        user_data_dir=profile.user_data_dir,
        name=request.name,
        url=request.url,
        folder=request.folder,
    )

    if not result:
        raise HTTPException(
            status_code=500,
            detail={"code": "BOOKMARK_ADD_FAILED", "message": "Failed to add bookmark to Chrome"},
        )

    logger.info("chrome_bookmark_added", profile_id=profile_id, name=request.name)

    return ChromeBookmarkResponse(
        id=result.get("id"),
        name=result.get("name", ""),
        url=result.get("url", ""),
        folder=request.folder,
        date_added=result.get("date_added"),
    )


@router.delete("/profiles/{profile_id}/chrome-bookmarks")
async def remove_chrome_bookmark(
    profile_id: str,
    url: str = Query(..., description="URL of the bookmark to remove"),
    name: str | None = Query(None, description="Optional name to match"),
) -> dict[str, bool]:
    """
    Remove a bookmark from Chrome's bookmarks file.

    Args:
        profile_id: UUID of the profile
        url: URL of the bookmark to remove
        name: Optional name to match

    Returns:
        Success status
    """
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    removed = ProfileDataService.remove_bookmark_from_chrome(
        user_data_dir=profile.user_data_dir,
        url=url,
        name=name,
    )

    logger.info("chrome_bookmark_removed", profile_id=profile_id, url=url, removed=removed)

    return {"removed": removed}


@router.post("/profiles/{profile_id}/chrome-bookmarks/sync", response_model=ChromeBookmarkSyncResponse)
async def sync_bookmarks_to_chrome(profile_id: str) -> ChromeBookmarkSyncResponse:
    """
    Sync all SuperBrowser bookmarks to Chrome's bookmarks file.

    This copies all bookmarks from the SuperBrowser database to the browser's
    actual bookmarks file, making them visible in the bookmark bar.

    Args:
        profile_id: UUID of the profile

    Returns:
        Sync statistics
    """
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    # Get bookmarks from database
    db_bookmarks, total = await BookmarkRepository.get_by_profile(profile_id, limit=10000)

    # Convert to list of dicts
    bookmarks_list = [
        {
            "name": b.name,
            "url": b.url,
            "folder": b.folder,
        }
        for b in db_bookmarks
    ]

    # Sync to Chrome
    synced, errors = ProfileDataService.sync_bookmarks_to_chrome(
        profile.user_data_dir, bookmarks_list
    )

    logger.info(
        "bookmarks_synced_to_chrome",
        profile_id=profile_id,
        synced=synced,
        errors=len(errors),
    )

    return ChromeBookmarkSyncResponse(
        synced=synced,
        failed=len(errors),
        errors=errors,
    )
