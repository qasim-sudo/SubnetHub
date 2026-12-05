"""Subnet routes: admins create and change lab subnets; logged-in users can read them."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import ipam
from app.database import get_db
from app.deps import get_current_user, require_admin
from app.models import Lab, Subnet, User
from app.responses import success
from app.schemas import SubnetIn, SubnetUpdate

router = APIRouter(prefix="/subnets", tags=["subnets"])


def get_subnet_or_404(db, subnet_id):
    subnet = db.get(Subnet, subnet_id)
    if subnet is None:
        raise HTTPException(status_code=404, detail="Subnet not found")
    return subnet


def subnet_to_dict(db, subnet):
    lab = db.get(Lab, subnet.lab_id)
    # No IPs are given out yet (that comes with allocations), so nothing is used.
    device_count = 0
    reserved_count = 0
    data = {
        "id": subnet.id,
        "lab_id": subnet.lab_id,
        "lab_name": lab.name,
        "cidr": subnet.cidr,
        "description": subnet.description,
        "created_at": subnet.created_at,
    }
    details = ipam.subnet_details(subnet.cidr, subnet.gateway, device_count, reserved_count)
    data.update(details)
    return data


@router.get("")
def list_subnets(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    subnets = db.scalars(select(Subnet).order_by(Subnet.cidr)).all()
    result = []
    for subnet in subnets:
        result.append(subnet_to_dict(db, subnet))
    return success(result, "Subnets")


@router.get("/{subnet_id}")
def get_subnet(subnet_id: int, user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    subnet = get_subnet_or_404(db, subnet_id)
    return success(subnet_to_dict(db, subnet), "Subnet")


@router.post("", status_code=201)
def create_subnet(body: SubnetIn, admin: User = Depends(require_admin),
                  db: Session = Depends(get_db)):
    lab = db.get(Lab, body.lab_id)
    if lab is None:
        raise HTTPException(status_code=404, detail="Lab not found")
    if db.scalars(select(Subnet).where(Subnet.lab_id == lab.id)).first() is not None:
        raise HTTPException(status_code=400, detail="This lab already has a subnet")

    try:
        network = ipam.parse_subnet_cidr(body.cidr)
    except ValueError as problem:
        raise HTTPException(status_code=400, detail=str(problem))
    try:
        gateway_address = ipam.check_host_in_network(network, body.gateway)
    except ValueError as problem:
        raise HTTPException(status_code=400, detail="Gateway problem: " + str(problem))

    # Two labs must never share addresses, so no subnet may overlap another.
    existing_cidrs = []
    for subnet in db.scalars(select(Subnet)).all():
        existing_cidrs.append(subnet.cidr)
    overlap = ipam.find_overlap(network, existing_cidrs)
    if overlap is not None:
        raise HTTPException(status_code=400, detail=str(network) + " overlaps existing subnet " + overlap)

    subnet = Subnet(lab_id=lab.id, cidr=str(network), gateway=str(gateway_address),
                    description=body.description)
    db.add(subnet)
    db.commit()
    db.refresh(subnet)
    return success(subnet_to_dict(db, subnet), "Subnet created", 201)


@router.patch("/{subnet_id}")
def update_subnet(subnet_id: int, body: SubnetUpdate, admin: User = Depends(require_admin),
                  db: Session = Depends(get_db)):
    subnet = get_subnet_or_404(db, subnet_id)
    if body.gateway is not None:
        try:
            address = ipam.check_host_in_network(ipam.parse_subnet_cidr(subnet.cidr), body.gateway)
        except ValueError as problem:
            raise HTTPException(status_code=400, detail="Gateway problem: " + str(problem))
        new_gateway = str(address)
        subnet.gateway = new_gateway
    if body.description is not None:
        subnet.description = body.description
    db.commit()
    return success(subnet_to_dict(db, subnet), "Subnet updated")


@router.delete("/{subnet_id}")
def delete_subnet(subnet_id: int, admin: User = Depends(require_admin),
                  db: Session = Depends(get_db)):
    subnet = get_subnet_or_404(db, subnet_id)
    db.delete(subnet)
    db.commit()
    return success(None, "Subnet deleted")
