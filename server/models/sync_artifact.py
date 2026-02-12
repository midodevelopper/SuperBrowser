"""SyncArtifact model for sync server.

Represents synced artifacts like bookmarks, proxies, extensions, and audit events.
"""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class ArtifactType(str, Enum):
    """Types of artifacts that can be synced."""

    BOOKMARKS = "bookmarks"
    PROXIES = "proxies"
    EXTENSIONS = "extensions"
    AUDIT = "audit"
    COOKIES = "cookies"
    SETTINGS = "settings"
    ANTI_DETECT_POLICY = "anti_detect_policy"
    TLS_PROFILE = "tls_profile"
    DNS_RESOLVER = "dns_resolver"


class SyncArtifactCreate(BaseModel):
    """Request to create/update a synced artifact."""

    artifact_type: ArtifactType
    local_id: str = Field(..., description="Artifact ID from client")
    data: dict[str, Any] = Field(..., description="Artifact data")
    version: int = Field(default=1, description="Version for conflict detection")


class SyncArtifact(BaseModel):
    """SyncArtifact model as stored in MongoDB.

    MongoDB Schema:
    {
        _id: ObjectId,
        user_id: ObjectId (indexed),
        artifact_type: String,  # "bookmarks", "proxies", "extensions", "audit", etc.
        local_id: String,
        data: Object,
        version: Number,
        updated_at: DateTime,
        deleted: Boolean
    }
    """

    id: str
    user_id: str
    artifact_type: ArtifactType
    local_id: str
    data: dict[str, Any]
    version: int
    updated_at: datetime
    deleted: bool = False

    @classmethod
    def from_mongo(cls, doc: dict[str, Any]) -> "SyncArtifact":
        """Create from MongoDB document."""
        return cls(
            id=str(doc["_id"]),
            user_id=str(doc["user_id"]),
            artifact_type=ArtifactType(doc["artifact_type"]),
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
            "item_type": self.artifact_type.value,
            "data": self.data,
            "updated_at": self.updated_at,
            "deleted": self.deleted,
            "version": self.version,
        }
