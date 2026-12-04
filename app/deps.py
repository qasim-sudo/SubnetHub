"""Login and role checks that routes add with Depends().

get_current_user -> 401 if not logged in.  require_admin -> 403 if logged in but not an admin.
"""

import jwt
from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.config import COOKIE_NAME
from app.database import get_db
from app.models import User
from app.security import decode_access_token


def find_user_from_cookie(request, db):
    """Read the JWT cookie and return (user, problem). One of the two is None."""
    token = request.cookies.get(COOKIE_NAME)
    if token is None:
        return None, "Not logged in"

    try:
        claims = decode_access_token(token)
    except jwt.ExpiredSignatureError:
        return None, "Session expired, please log in again"
    except jwt.InvalidTokenError:
        # Wrong signature, changed by someone, or not a JWT at all.
        return None, "Invalid login token"

    user = db.get(User, int(claims["sub"]))
    if user is None:
        return None, "User no longer exists"
    return user, None


def get_current_user(request: Request, db: Session = Depends(get_db)):
    """Use on every route that needs a logged-in user. Gives 401 if there is none."""
    user, problem = find_user_from_cookie(request, db)
    if user is None:
        raise HTTPException(status_code=401, detail=problem)
    return user


def get_optional_user(request: Request, db: Session = Depends(get_db)):
    """Like get_current_user, but returns None instead of raising 401."""
    user, problem = find_user_from_cookie(request, db)
    return user


def require_admin(user: User = Depends(get_current_user)):
    """Use on admin-only routes. Logged in but not admin gives 403."""
    # We check the role saved in the database, so a demoted admin loses access at once.
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admins only")
    return user
