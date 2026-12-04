"""Pydantic models: they check every request body on the server before we use it.

Bad input makes FastAPI raise a validation error, which app/main.py turns into a 400.
"""

from datetime import time

from pydantic import BaseModel, Field, field_validator

def clean_email(value):
    """Trim and lowercase an email, and do a simple format check."""
    email = value.strip().lower()
    parts = email.split("@")
    if len(parts) != 2 or parts[0] == "" or "." not in parts[1]:
        raise ValueError("must be a valid email address like name@example.com")
    if " " in email:
        raise ValueError("must not contain spaces")
    return email


def check_password_length(value):
    """bcrypt only uses the first 72 bytes of a password, so we refuse longer ones."""
    if len(value.encode("utf-8")) > 72:
        raise ValueError("must be at most 72 bytes long")
    return value


# ---------- Auth ----------

class RegisterIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: str = Field(max_length=255)
    password: str = Field(min_length=8)

    @field_validator("email")
    @classmethod
    def email_is_valid(cls, value):
        return clean_email(value)

    @field_validator("password")
    @classmethod
    def password_not_too_long(cls, value):
        return check_password_length(value)


class LoginIn(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=200)


class PasswordChangeIn(BaseModel):
    old_password: str = Field(min_length=1, max_length=200)
    new_password: str = Field(min_length=8)

    @field_validator("new_password")
    @classmethod
    def password_not_too_long(cls, value):
        return check_password_length(value)
