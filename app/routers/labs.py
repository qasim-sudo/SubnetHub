"""Lab routes. Any logged-in user can read labs; only admins can change them."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import IpRequest, Lab, Subnet, User
from app.responses import success
from app.schemas import LabIn
from app.security import get_current_user, require_admin

router = APIRouter(prefix="/labs", tags=["labs"])


def lab_to_dict(lab, subnet):
    subnet_cidr = None
    if subnet is not None:
        subnet_cidr = subnet.cidr
    return {
        "id": lab.id,
        "name": lab.name,
        "building": lab.building,
        "description": lab.description,
        "subnet": subnet_cidr,
        "created_at": lab.created_at,
    }


def get_lab_or_404(db, lab_id):
    lab = db.get(Lab, lab_id)
    if lab is None:
        raise HTTPException(status_code=404, detail="Lab not found")
    return lab


def find_lab_subnet(db, lab_id):
    return db.scalars(select(Subnet).where(Subnet.lab_id == lab_id)).first()


def check_name_is_free(db, name, current_lab_id):
    """Raise 400 if another lab already uses this name."""
    other = db.scalars(select(Lab).where(Lab.name == name)).first()
    if other is not None and other.id != current_lab_id:
        raise HTTPException(status_code=400, detail="A lab with this name already exists")


@router.get("")
def list_labs(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    labs = db.scalars(select(Lab).order_by(Lab.name)).all()
    result = []
    for lab in labs:
        result.append(lab_to_dict(lab, find_lab_subnet(db, lab.id)))
    return success(result, "Labs")


@router.get("/{lab_id}")
def get_lab(lab_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    lab = get_lab_or_404(db, lab_id)
    return success(lab_to_dict(lab, find_lab_subnet(db, lab.id)), "Lab")


@router.post("", status_code=201)
def create_lab(body: LabIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    name = body.name.strip()
    check_name_is_free(db, name, None)
    lab = Lab(name=name, building=body.building.strip(), description=body.description)
    db.add(lab)
    db.commit()
    db.refresh(lab)
    return success(lab_to_dict(lab, None), "Lab created", 201)


@router.put("/{lab_id}")
def update_lab(lab_id: int, body: LabIn, admin: User = Depends(require_admin),
               db: Session = Depends(get_db)):
    lab = get_lab_or_404(db, lab_id)
    name = body.name.strip()
    check_name_is_free(db, name, lab.id)
    lab.name = name
    lab.building = body.building.strip()
    lab.description = body.description
    db.commit()
    return success(lab_to_dict(lab, find_lab_subnet(db, lab.id)), "Lab updated")


@router.delete("/{lab_id}")
def delete_lab(lab_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    lab = get_lab_or_404(db, lab_id)
    if find_lab_subnet(db, lab.id) is not None:
        raise HTTPException(status_code=400, detail="Delete the lab's subnet first")
    request = db.scalars(select(IpRequest).where(IpRequest.lab_id == lab.id)).first()
    if request is not None:
        raise HTTPException(status_code=400, detail="This lab has IP requests, it cannot be deleted")
    db.delete(lab)
    db.commit()
    return success(None, "Lab deleted")
