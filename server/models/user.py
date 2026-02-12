"""User model for sync server."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    """User creation request."""

    email: EmailStr
    password: str = Field(..., min_length=8)


class User(BaseModel):
    """User response model (without password)."""

    id: str
    email: EmailStr
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class UserInDB(BaseModel):
    """User model as stored in MongoDB."""

    email: EmailStr
    password_hash: str
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_mongo(cls, doc: dict[str, Any]) -> "UserInDB":
        """Create from MongoDB document."""
        return cls(
            email=doc["email"],
            password_hash=doc["password_hash"],
            created_at=doc["created_at"],
            updated_at=doc["updated_at"],
        )
