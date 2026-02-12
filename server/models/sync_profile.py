"""SyncProfile model for sync server.

Represents a browser profile synced to the cloud.
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class SyncProfileCreate(BaseModel):
    """Request to create/update a synced profile."""

    local_id: str = Field(..., description="Profile ID from client")
    data: dict[str, Any] = Field(..., description="Full profile configuration")
    version: int = Field(default=1, description="Version for conflict detection")


class SyncProfileUpdate(BaseModel):
    """Request to update a synced profile."""

    data: dict[str, Any] | None = None
    version: int | None = None
    deleted: bool | None = None


class SyncProfile(BaseModel):
    """SyncProfile model as stored in MongoDB.

    MongoDB Schema:
    {
        _id: ObjectId,
        user_id: ObjectId (indexed),
        local_id: String,  # Profile ID from client
        data: Object,      # Full profile config (name, group, tags, config_json, etc.)
        version: Number,   # For conflict detection
        updated_at: DateTime,
        deleted: Boolean
    }
    """

    id: str
    user_id: str
    local_id: str
    data: dict[str, Any]
    version: int
    updated_at: datetime
    deleted: bool = False

    @classmethod
    def from_mongo(cls, doc: dict[str, Any]) -> "SyncProfile":
        """Create from MongoDB document."""
        return cls(
            id=str(doc["_id"]),
            user_id=str(doc["user_id"]),
            local_id=doc["local_id"],
            data=doc["data"],
            version=doc["version"],
            updated_at=doc["updated_at"],
            deleted=doc.get("deleted", False),
        )

    def to_sync_item(self) -> dict[str, Any]:
        """Convert to sync item format for API response."""
        return {
            "item_id": self.local_id,
            "item_type": "profile",
            "data": self.data,
            "updated_at": self.updated_at,
            "deleted": self.deleted,
            "version": self.version,
        }
