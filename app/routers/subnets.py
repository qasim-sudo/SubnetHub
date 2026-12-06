"""Subnet routes: admins create and change lab subnets; logged-in users can read them."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import subnet_math
from app.database import get_db
from app.models import IpAllocation, Lab, Subnet, User
from app.responses import success
from app.schemas import SubnetIn, SubnetUpdate
from app.security import get_current_user, require_admin

router = APIRouter(prefix="/subnets", tags=["subnets"])


def get_subnet_or_404(db, subnet_id):
    subnet = db.get(Subnet, subnet_id)
    if subnet is None:
        raise HTTPException(status_code=404, detail="Subnet not found")
    return subnet


def count_used_ips(db, subnet_id):
    """How many IPs of this subnet are given to devices right now."""
    rows = db.scalars(select(IpAllocation).where(IpAllocation.subnet_id == subnet_id)).all()
    return len(rows)


def subnet_to_dict(db, subnet):
    lab = db.get(Lab, subnet.lab_id)
    data = {
        "id": subnet.id,
        "lab_id": subnet.lab_id,
        "lab_name": lab.name,
        "cidr": subnet.cidr,
        "description": subnet.description,
        "created_at": subnet.created_at,
    }
    used_count = count_used_ips(db, subnet.id)
    details = subnet_math.subnet_details(subnet.cidr, subnet.gateway, used_count)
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
        network = subnet_math.parse_subnet_cidr(body.cidr)
    except ValueError as problem:
        raise HTTPException(status_code=400, detail=str(problem))
    try:
        gateway_address = subnet_math.check_host_in_network(network, body.gateway)
    except ValueError as problem:
        raise HTTPException(status_code=400, detail="Gateway problem: " + str(problem))

    # Two labs must never share addresses, so no subnet may overlap another.
    existing_cidrs = []
    for subnet in db.scalars(select(Subnet)).all():
        existing_cidrs.append(subnet.cidr)
    overlap = subnet_math.find_overlap(network, existing_cidrs)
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
            address = subnet_math.check_host_in_network(subnet_math.parse_subnet_cidr(subnet.cidr), body.gateway)
        except ValueError as problem:
            raise HTTPException(status_code=400, detail="Gateway problem: " + str(problem))
        new_gateway = str(address)
        # The new gateway must not be an IP that a device already has.
        query = select(IpAllocation).where(IpAllocation.subnet_id == subnet.id,
                                           IpAllocation.ip_address == new_gateway)
        if db.scalars(query).first() is not None:
            raise HTTPException(status_code=400, detail=new_gateway + " is already in use")
        subnet.gateway = new_gateway
    if body.description is not None:
        subnet.description = body.description
    db.commit()
    return success(subnet_to_dict(db, subnet), "Subnet updated")


@router.delete("/{subnet_id}")
def delete_subnet(subnet_id: int, admin: User = Depends(require_admin),
                  db: Session = Depends(get_db)):
    subnet = get_subnet_or_404(db, subnet_id)
    if count_used_ips(db, subnet.id) > 0:
        raise HTTPException(status_code=400, detail="Subnet still has IPs in use, release them first")
    db.delete(subnet)
    db.commit()
    return success(None, "Subnet deleted")
