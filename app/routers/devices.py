"""Device routes. The MAC address is encrypted with Fernet before it is saved."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Device, IpAllocation, IpRequest, User
from app.responses import success
from app.schemas import DeviceIn
from app.security import decrypt_text, encrypt_text

router = APIRouter(prefix="/devices", tags=["devices"])


def device_to_dict(db, device):
    """Device data for the API. The MAC is decrypted here, only for the response."""
    allocation = db.scalars(select(IpAllocation).where(IpAllocation.device_id == device.id)).first()
    ip_address = None
    if allocation is not None:
        ip_address = allocation.ip_address
    return {
        "id": device.id,
        "owner_id": device.owner_id,
        "name": device.name,
        "device_type": device.device_type,
        "mac": decrypt_text(device.mac_encrypted),
        "ip_address": ip_address,
        "created_at": device.created_at,
    }


def get_device_for_user(db, device_id, user):
    """Return the device if the user owns it or is an admin. 404 / 403 otherwise."""
    device = db.get(Device, device_id)
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")
    if device.owner_id != user.id and user.role != "admin":
        raise HTTPException(status_code=403, detail="This is not your device")
    return device


@router.post("", status_code=201)
def create_device(body: DeviceIn, user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    device = Device(
        owner_id=user.id,
        name=body.name.strip(),
        device_type=body.device_type,
        mac_encrypted=encrypt_text(body.mac),
    )
    db.add(device)
    db.commit()
    db.refresh(device)
    return success(device_to_dict(db, device), "Device created", 201)


@router.get("")
def list_devices(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    # A normal user sees only their own devices; an admin sees all of them.
    query = select(Device).order_by(Device.id)
    if user.role != "admin":
        query = query.where(Device.owner_id == user.id)
    devices = db.scalars(query).all()
    result = []
    for device in devices:
        result.append(device_to_dict(db, device))
    return success(result, "Devices")


@router.get("/{device_id}")
def get_device(device_id: int, user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    device = get_device_for_user(db, device_id, user)
    return success(device_to_dict(db, device), "Device")


@router.delete("/{device_id}")
def delete_device(device_id: int, user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    device = get_device_for_user(db, device_id, user)
    allocation = db.scalars(select(IpAllocation).where(IpAllocation.device_id == device.id)).first()
    if allocation is not None:
        raise HTTPException(status_code=400, detail="Release the device's IP first")

    # Old requests for this device are no longer useful, remove them with it.
    requests = db.scalars(select(IpRequest).where(IpRequest.device_id == device.id)).all()
    for request in requests:
        db.delete(request)
    # flush() sends these deletes to the database now, before the device is deleted,
    # because the requests point at the device (foreign key).
    db.flush()
    db.delete(device)
    db.commit()
    return success(None, "Device deleted")
