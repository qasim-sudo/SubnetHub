"""IP request routes: a user asks for an IP for a device in a lab; an admin can reject it.

Approving a request gives out an IP, so that route lives in app/routers/allocations.py.
"""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Device, IpAllocation, IpRequest, Lab, User
from app.responses import success
from app.schemas import IpRequestIn, RejectIn
from app.security import get_current_user, require_admin

router = APIRouter(prefix="/ip-requests", tags=["ip requests"])

STATUSES = ["pending", "approved", "rejected"]


def request_to_dict(db, ip_request):
    device = db.get(Device, ip_request.device_id)
    lab = db.get(Lab, ip_request.lab_id)
    return {
        "id": ip_request.id,
        "device_id": ip_request.device_id,
        "device_name": device.name,
        "lab_id": ip_request.lab_id,
        "lab_name": lab.name,
        "requested_by": ip_request.requested_by,
        "reason": ip_request.reason,
        "status": ip_request.status,
        "admin_note": ip_request.admin_note,
        "created_at": ip_request.created_at,
        "decided_at": ip_request.decided_at,
        "decided_by": ip_request.decided_by,
    }


def get_pending_request_or_error(db, request_id):
    ip_request = db.get(IpRequest, request_id)
    if ip_request is None:
        raise HTTPException(status_code=404, detail="IP request not found")
    if ip_request.status != "pending":
        raise HTTPException(status_code=400, detail="This request is already " + ip_request.status)
    return ip_request


def device_has_ip(db, device_id):
    query = select(IpAllocation).where(IpAllocation.device_id == device_id)
    return db.scalars(query).first() is not None


@router.post("", status_code=201)
def create_request(body: IpRequestIn, user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    device = db.get(Device, body.device_id)
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")
    if device.owner_id != user.id:
        raise HTTPException(status_code=403, detail="You can only request IPs for your own devices")
    if db.get(Lab, body.lab_id) is None:
        raise HTTPException(status_code=404, detail="Lab not found")

    if device_has_ip(db, device.id):
        raise HTTPException(status_code=400, detail="This device already has an IP")
    query = select(IpRequest).where(IpRequest.device_id == device.id, IpRequest.status == "pending")
    if db.scalars(query).first() is not None:
        raise HTTPException(status_code=400, detail="This device already has a pending request")

    ip_request = IpRequest(device_id=device.id, lab_id=body.lab_id, requested_by=user.id,
                           reason=body.reason, status="pending")
    db.add(ip_request)
    db.commit()
    db.refresh(ip_request)
    return success(request_to_dict(db, ip_request), "IP request created", 201)


@router.get("")
def list_requests(status: str | None = None, user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    query = select(IpRequest).order_by(IpRequest.created_at.desc())
    if user.role != "admin":
        query = query.where(IpRequest.requested_by == user.id)
    if status is not None:
        if status not in STATUSES:
            raise HTTPException(status_code=400, detail="status must be pending, approved or rejected")
        query = query.where(IpRequest.status == status)

    result = []
    for ip_request in db.scalars(query).all():
        result.append(request_to_dict(db, ip_request))
    return success(result, "IP requests")


@router.patch("/{request_id}/reject")
def reject_request(request_id: int, body: RejectIn, admin: User = Depends(require_admin),
                   db: Session = Depends(get_db)):
    ip_request = get_pending_request_or_error(db, request_id)
    ip_request.status = "rejected"
    ip_request.admin_note = body.note
    ip_request.decided_at = datetime.now(timezone.utc)
    ip_request.decided_by = admin.id
    db.commit()
    return success(request_to_dict(db, ip_request), "Request rejected")
