"""Device management endpoints."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel

from routes.auth import get_current_user

router = APIRouter()


# ============================================================================
# Models
# ============================================================================


class DeviceRegister(BaseModel):
    """Device registration request."""

    device_name: str
    device_type: str = "desktop"  # "desktop" | "laptop" | "mobile"
    os_info: str | None = None


class DeviceResponse(BaseModel):
    """Device response."""

    device_id: str
    device_name: str
    device_type: str
    os_info: str | None
    last_sync: datetime | None
    registered_at: datetime


class DeviceList(BaseModel):
    """List of devices response."""

    devices: list[DeviceResponse]
    total: int


# ============================================================================
# Endpoints
# ============================================================================


@router.post("/register", response_model=DeviceResponse, status_code=status.HTTP_201_CREATED)
async def register_device(
    request: Request,
    device_data: DeviceRegister,
    current_user: Annotated[dict, Depends(get_current_user)],
):
    """
    Register a new device for the current user.
    """
    db = request.app.state.db
    user_id = str(current_user["_id"])

    # Generate device ID
    import uuid

    device_id = str(uuid.uuid4())

    device_doc = {
        "user_id": user_id,
        "device_id": device_id,
        "device_name": device_data.device_name,
        "device_type": device_data.device_type,
        "os_info": device_data.os_info,
        "last_sync": None,
        "registered_at": datetime.utcnow(),
    }

    await db.devices.insert_one(device_doc)

    return DeviceResponse(
        device_id=device_id,
        device_name=device_data.device_name,
        device_type=device_data.device_type,
        os_info=device_data.os_info,
        last_sync=None,
        registered_at=device_doc["registered_at"],
    )


@router.get("/list", response_model=DeviceList)
async def list_devices(
    request: Request,
    current_user: Annotated[dict, Depends(get_current_user)],
):
    """
    List all registered devices for the current user.
    """
    db = request.app.state.db
    user_id = str(current_user["_id"])

    cursor = db.devices.find({"user_id": user_id})
    devices = []

    async for device in cursor:
        devices.append(
            DeviceResponse(
                device_id=device["device_id"],
                device_name=device["device_name"],
                device_type=device["device_type"],
                os_info=device.get("os_info"),
                last_sync=device.get("last_sync"),
                registered_at=device["registered_at"],
            )
        )

    return DeviceList(devices=devices, total=len(devices))


@router.delete("/{device_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_device(
    request: Request,
    device_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
):
    """
    Revoke/delete a device registration.
    """
    db = request.app.state.db
    user_id = str(current_user["_id"])

    result = await db.devices.delete_one({"user_id": user_id, "device_id": device_id})

    if result.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found",
        )
