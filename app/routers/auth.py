"""Auth routes: register, login, logout, me and change password."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import COOKIE_NAME, COOKIE_SECURE, JWT_EXPIRE_MINUTES
from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.responses import success
from app.schemas import LoginIn, PasswordChangeIn, RegisterIn
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


def user_to_dict(user):
    """The user fields that are safe to send back (never the password hash)."""
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role,
        "created_at": user.created_at,
    }


@router.post("/register", status_code=201)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    existing = db.scalars(select(User).where(User.email == body.email)).first()
    if existing is not None:
        raise HTTPException(status_code=400, detail="This email is already registered")

    # New accounts are always normal users. Admins are made with scripts/create_admin.py.
    user = User(
        full_name=body.full_name.strip(),
        email=body.email,
        password_hash=hash_password(body.password),
        role="user",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return success(user_to_dict(user), "Account created", 201)


@router.post("/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    email = body.email.strip().lower()
    user = db.scalars(select(User).where(User.email == email)).first()

    # Same message for "no such email" and "wrong password",
    # so nobody can find out which emails have accounts.
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Wrong email or password")

    token = create_access_token(user.id, user.role)
    response = success(user_to_dict(user), "Logged in")
    # The token goes only in the cookie. httponly: JavaScript cannot read it.
    # samesite=strict: the browser does not send it from other websites.
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        max_age=JWT_EXPIRE_MINUTES * 60,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="strict",
        path="/",
    )
    return response


@router.post("/logout")
def logout():
    response = success(None, "Logged out")
    response.delete_cookie(key=COOKIE_NAME, httponly=True, secure=COOKIE_SECURE,
                           samesite="strict", path="/")
    return response


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return success(user_to_dict(user), "Current user")


@router.put("/password")
def change_password(body: PasswordChangeIn, user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    if not verify_password(body.old_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Old password is wrong")

    user.password_hash = hash_password(body.new_password)
    db.commit()
    return success(None, "Password changed")
