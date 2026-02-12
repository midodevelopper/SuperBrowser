"""Device model for sync server."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class DeviceCreate(BaseModel):
    """Device registration request."""

    device_name: str = Field(..., min_length=1, max_length=100)
    device_type: str = Field(default="desktop")  # desktop, laptop, mobile
    os_info: str | None = None


class Device(BaseModel):
    """Device model as stored in MongoDB."""

    user_id: str
    device_id: str
    device_name: str
    device_type: str
    os_info: str | None = None
    last_sync_at: datetime | None = None
    created_at: datetime
    revoked: bool = False

    @classmethod
    def from_mongo(cls, doc: dict[str, Any]) -> "Device":
        """Create from MongoDB document."""
        return cls(
            user_id=str(doc["user_id"]),
            device_id=doc["device_id"],
            device_name=doc["device_name"],
            device_type=doc.get("device_type", "desktop"),
            os_info=doc.get("os_info"),
            last_sync_at=doc.get("last_sync_at"),
            created_at=doc["created_at"],
            revoked=doc.get("revoked", False),
        )


class DeviceResponse(BaseModel):
    """Device response for API."""

    device_id: str
    device_name: str
    device_type: str
    os_info: str | None
    last_sync_at: datetime | None
    created_at: datetime
    revoked: bool = False

    class Config:
        from_attributes = True
