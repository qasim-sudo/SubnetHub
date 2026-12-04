"""Security helpers: bcrypt password hashing, JWT tokens and Fernet encryption."""

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from cryptography.fernet import Fernet

from app.config import FERNET_KEY, JWT_ALGORITHM, JWT_EXPIRE_MINUTES, JWT_SECRET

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
