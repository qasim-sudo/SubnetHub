"""Security: bcrypt passwords, JWT tokens, Fernet encryption, and the login/role checks.

get_current_user -> 401 if not logged in.  require_admin -> 403 if logged in but not an admin.
"""

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from cryptography.fernet import Fernet
from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.config import COOKIE_NAME, FERNET_KEY, JWT_ALGORITHM, JWT_EXPIRE_MINUTES, JWT_SECRET
from app.database import get_db
from app.models import User

fernet = Fernet(FERNET_KEY)


# ---------- Passwords (bcrypt) ----------

def hash_password(password):
    """Return a bcrypt hash. The salt is random, so the same password gives a new hash each time."""
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(password, password_hash):
    """Check a password against a stored bcrypt hash."""
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        # For example a password longer than bcrypt allows.
        return False


# ---------- JWT ----------

def create_access_token(user_id, role):
    """Make a signed JWT that says who the user is and when it expires."""
    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=JWT_EXPIRE_MINUTES)
    claims = {
        "sub": str(user_id),  # "subject": the user id (PyJWT wants a string)
        "role": role,
        "iat": now,           # issued at
        "exp": expires,       # expiry, checked automatically by jwt.decode()
    }
    return jwt.encode(claims, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_access_token(token):
    """Check the signature and expiry, then return the claims.

    Raises jwt.ExpiredSignatureError or jwt.InvalidTokenError if the token is bad.
    """
    # algorithms=[...] stops an attacker from choosing a weaker algorithm such as "none".
    return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])


# ---------- Field encryption (Fernet) ----------

def encrypt_text(plain_text):
    token = fernet.encrypt(plain_text.encode("utf-8"))
    return token.decode("utf-8")


def decrypt_text(encrypted_text):
    plain = fernet.decrypt(encrypted_text.encode("utf-8"))
    return plain.decode("utf-8")


# ---------- Login and role checks (routes add these with Depends) ----------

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


def require_admin(user: User = Depends(get_current_user)):
    """Use on admin-only routes. Logged in but not admin gives 403."""
    # We check the role saved in the database, so a demoted admin loses access at once.
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admins only")
    return user
