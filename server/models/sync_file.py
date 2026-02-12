"""SyncFile model for sync server.

Represents synced binary files using GridFS (cookies, storage_state, session exports).
"""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class FileType(str, Enum):
    """Types of files that can be synced via GridFS."""

    COOKIES = "cookies"
    STORAGE_STATE = "storage_state"
    SESSION_EXPORT = "session_export"
    EXTENSION_DATA = "extension_data"


class SyncFileCreate(BaseModel):
    """Request to upload a synced file."""

    artifact_type: FileType
    local_id: str = Field(..., description="Associated profile/artifact ID")
    checksum: str = Field(..., description="SHA256 checksum of file content")
    version: int = Field(default=1, description="Version for conflict detection")


class SyncFile(BaseModel):
    """SyncFile model as stored in MongoDB (GridFS metadata).

    MongoDB Schema:
    {
        _id: ObjectId,
        user_id: ObjectId,
        artifact_type: String,  # "cookies", "storage_state", "session_export"
        local_id: String,
        file_id: ObjectId,      # GridFS file reference
        checksum: String,       # SHA256 for deduplication
        version: Number,
        uploaded_at: DateTime
    }
    """

    id: str
    user_id: str
    artifact_type: FileType
    local_id: str
    file_id: str
    checksum: str
    version: int
    uploaded_at: datetime

    @classmethod
    def from_mongo(cls, doc: dict[str, Any]) -> "SyncFile":
        """Create from MongoDB document."""
        return cls(
            id=str(doc["_id"]),
            user_id=str(doc["user_id"]),
            artifact_type=FileType(doc["artifact_type"]),
            local_id=doc["local_id"],
            file_id=str(doc["file_id"]),
            checksum=doc["checksum"],
            version=doc["version"],
            uploaded_at=doc["uploaded_at"],
        )

    def to_response(self) -> dict[str, Any]:
        """Convert to API response format."""
        return {
            "id": self.id,
            "artifact_type": self.artifact_type.value,
            "local_id": self.local_id,
            "checksum": self.checksum,
            "version": self.version,
            "uploaded_at": self.uploaded_at.isoformat(),
        }
