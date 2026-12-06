"""Giving out and taking back IPs: approve a request, list allocations, release an IP."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import subnet_math
from app.database import get_db
from app.models import Device, IpAllocation, IpRequest, Subnet, User
from app.responses import success
from app.security import get_current_user, require_admin

router = APIRouter(tags=["allocations"])


def allocation_to_dict(db, allocation):
    subnet = db.get(Subnet, allocation.subnet_id)
    device = db.get(Device, allocation.device_id)
    return {
        "id": allocation.id,
        "subnet_id": allocation.subnet_id,
        "cidr": subnet.cidr,
        "ip_address": allocation.ip_address,
        "device_id": allocation.device_id,
        "device_name": device.name,
        "owner_id": device.owner_id,
        "allocated_at": allocation.allocated_at,
        "allocated_by": allocation.allocated_by,
    }


def get_used_ips(db, subnet_id):
    """All IPs in the subnet that are already given to a device."""
    rows = db.scalars(select(IpAllocation).where(IpAllocation.subnet_id == subnet_id)).all()
    used_ips = set()
    for row in rows:
        used_ips.add(row.ip_address)
    return used_ips


def pick_ip_for_lab(db, lab_id):
    """Return (subnet, next free IP) for a lab. 400 if it has no subnet or the subnet is full."""
    subnet = db.scalars(select(Subnet).where(Subnet.lab_id == lab_id)).first()
    if subnet is None:
        raise HTTPException(status_code=400, detail="This lab has no subnet yet")

    used_ips = get_used_ips(db, subnet.id)
    ip_text = subnet_math.find_next_free_ip(subnet.cidr, subnet.gateway, used_ips)
    if ip_text is None:
        raise HTTPException(status_code=400, detail="Subnet " + subnet.cidr + " is full")
    return subnet, ip_text


@router.patch("/ip-requests/{request_id}/approve")
def approve_request(request_id: int, admin: User = Depends(require_admin),
                    db: Session = Depends(get_db)):
    ip_request = db.get(IpRequest, request_id)
    if ip_request is None:
        raise HTTPException(status_code=404, detail="IP request not found")
    if ip_request.status != "pending":
        raise HTTPException(status_code=400, detail="This request is already " + ip_request.status)
    if db.scalars(select(IpAllocation).where(IpAllocation.device_id == ip_request.device_id)).first():
        raise HTTPException(status_code=400, detail="This device already has an IP")

    subnet, ip_text = pick_ip_for_lab(db, ip_request.lab_id)
    allocation = IpAllocation(subnet_id=subnet.id, ip_address=ip_text,
                              device_id=ip_request.device_id, allocated_by=admin.id)
    ip_request.status = "approved"
    ip_request.decided_at = datetime.now(timezone.utc)
    ip_request.decided_by = admin.id
    db.add(allocation)
    try:
        db.commit()
    except IntegrityError:
        # Two admins approved at the same moment and got the same IP. The database refused one.
        db.rollback()
        raise HTTPException(status_code=400, detail="That IP was just taken, please try again")
    db.refresh(allocation)
    return success(allocation_to_dict(db, allocation), "Approved, IP " + ip_text + " allocated")


@router.get("/allocations")
def list_allocations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    query = select(IpAllocation).order_by(IpAllocation.subnet_id, IpAllocation.id)
    if user.role != "admin":
        # A normal user sees only the IPs of their own devices.
        query = query.join(Device, IpAllocation.device_id == Device.id).where(Device.owner_id == user.id)
    result = []
    for allocation in db.scalars(query).all():
        result.append(allocation_to_dict(db, allocation))
    return success(result, "Allocations")


@router.post("/allocations/{allocation_id}/release")
def release_allocation(allocation_id: int, user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    allocation = db.get(IpAllocation, allocation_id)
    if allocation is None:
        raise HTTPException(status_code=404, detail="Allocation not found")
    device = db.get(Device, allocation.device_id)
    if device.owner_id != user.id and user.role != "admin":
        raise HTTPException(status_code=403, detail="This is not your IP")

    # Deleting the row frees the IP, so the next approve can give it out again.
    ip_text = allocation.ip_address
    db.delete(allocation)
    db.commit()
    return success({"ip_address": ip_text}, "IP " + ip_text + " released")
