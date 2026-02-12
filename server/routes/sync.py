"""Sync endpoints for profile synchronization."""

from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel

from config import settings
from routes.auth import get_current_user

router = APIRouter()


# ============================================================================
# Models
# ============================================================================


class SyncItem(BaseModel):
    """A single sync item (profile, setting, etc.)."""

    item_id: str
    item_type: str  # "profile" | "setting" | "policy"
    data: dict[str, Any]
    updated_at: datetime
    deleted: bool = False


class PushRequest(BaseModel):
    """Push sync request."""

    device_id: str
    items: list[SyncItem]
    last_sync_timestamp: datetime | None = None


class PushResponse(BaseModel):
    """Push sync response."""

    accepted: int
    rejected: int
    conflicts: list[dict]
    server_timestamp: datetime


class PullRequest(BaseModel):
    """Pull sync request."""

    device_id: str
    last_sync_timestamp: datetime | None = None
    item_types: list[str] | None = None  # Filter by type


class PullResponse(BaseModel):
    """Pull sync response."""

    items: list[SyncItem]
    total: int
    server_timestamp: datetime


class SyncStatus(BaseModel):
    """Sync status response."""

    last_sync: datetime | None
    pending_changes: int
    total_items: int


# ============================================================================
# Endpoints
# ============================================================================


@router.post("/push", response_model=PushResponse)
async def push_changes(
    request: Request,
    push_data: PushRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
):
    """
    Push local changes to the server.

    Handles conflict resolution based on server settings.
    """
    db = request.app.state.db
    user_id = str(current_user["_id"])

    # Verify device belongs to user
    device = await db.devices.find_one({"user_id": user_id, "device_id": push_data.device_id})
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not registered",
        )

    accepted = 0
    rejected = 0
    conflicts = []
    server_timestamp = datetime.utcnow()

    for item in push_data.items[: settings.MAX_SYNC_ITEMS_PER_REQUEST]:
        # Check for existing item
        existing = await db.sync_data.find_one({
            "user_id": user_id,
            "item_id": item.item_id,
            "item_type": item.item_type,
        })

        if existing:
            # Conflict resolution
            if settings.SYNC_CONFLICT_RESOLUTION == "latest_wins":
                if item.updated_at > existing["updated_at"]:
                    # Client wins
                    await db.sync_data.update_one(
                        {"_id": existing["_id"]},
                        {
                            "$set": {
                                "data": item.data,
                                "updated_at": item.updated_at,
                                "deleted": item.deleted,
                                "last_modified_by": push_data.device_id,
                            }
                        },
                    )
                    accepted += 1
                else:
                    # Server wins - conflict
                    conflicts.append({
                        "item_id": item.item_id,
                        "item_type": item.item_type,
                        "reason": "server_has_newer_version",
                        "server_updated_at": existing["updated_at"].isoformat(),
                    })
                    rejected += 1
            elif settings.SYNC_CONFLICT_RESOLUTION == "server_wins":
                conflicts.append({
                    "item_id": item.item_id,
                    "item_type": item.item_type,
                    "reason": "server_wins_policy",
                })
                rejected += 1
            else:  # client_wins
                await db.sync_data.update_one(
                    {"_id": existing["_id"]},
                    {
                        "$set": {
                            "data": item.data,
                            "updated_at": item.updated_at,
                            "deleted": item.deleted,
                            "last_modified_by": push_data.device_id,
                        }
                    },
                )
                accepted += 1
        else:
            # New item
            await db.sync_data.insert_one({
                "user_id": user_id,
                "item_id": item.item_id,
                "item_type": item.item_type,
                "data": item.data,
                "updated_at": item.updated_at,
                "deleted": item.deleted,
                "created_at": server_timestamp,
                "last_modified_by": push_data.device_id,
            })
            accepted += 1

    # Update device last_sync
    await db.devices.update_one(
        {"device_id": push_data.device_id},
        {"$set": {"last_sync": server_timestamp}},
    )

    return PushResponse(
        accepted=accepted,
        rejected=rejected,
        conflicts=conflicts,
        server_timestamp=server_timestamp,
    )


@router.post("/pull", response_model=PullResponse)
async def pull_changes(
    request: Request,
    pull_data: PullRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
):
    """
    Pull changes from the server.

    Returns items updated since last_sync_timestamp.
    """
    db = request.app.state.db
    user_id = str(current_user["_id"])
    server_timestamp = datetime.utcnow()

    # Build query
    query: dict[str, Any] = {"user_id": user_id}

    if pull_data.last_sync_timestamp:
        query["updated_at"] = {"$gt": pull_data.last_sync_timestamp}

    if pull_data.item_types:
        query["item_type"] = {"$in": pull_data.item_types}

    # Fetch items
    cursor = db.sync_data.find(query).sort("updated_at", -1).limit(settings.MAX_SYNC_ITEMS_PER_REQUEST)

    items = []
    async for doc in cursor:
        items.append(
            SyncItem(
                item_id=doc["item_id"],
                item_type=doc["item_type"],
                data=doc["data"],
                updated_at=doc["updated_at"],
                deleted=doc.get("deleted", False),
            )
        )

    # Update device last_sync
    await db.devices.update_one(
        {"device_id": pull_data.device_id},
        {"$set": {"last_sync": server_timestamp}},
    )

    return PullResponse(
        items=items,
        total=len(items),
        server_timestamp=server_timestamp,
    )


@router.get("/status", response_model=SyncStatus)
async def get_sync_status(
    request: Request,
    device_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
):
    """
    Get sync status for a device.
    """
    db = request.app.state.db
    user_id = str(current_user["_id"])

    # Get device info
    device = await db.devices.find_one({"user_id": user_id, "device_id": device_id})
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not registered",
        )

    # Count items
    total_items = await db.sync_data.count_documents({"user_id": user_id, "deleted": False})

    # Count pending changes (items updated since last sync)
    pending_query = {"user_id": user_id}
    if device.get("last_sync"):
        pending_query["updated_at"] = {"$gt": device["last_sync"]}
    pending_changes = await db.sync_data.count_documents(pending_query)

    return SyncStatus(
        last_sync=device.get("last_sync"),
        pending_changes=pending_changes,
        total_items=total_items,
    )
