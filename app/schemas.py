"""Pydantic models: they check every request body on the server before we use it.

Bad input makes FastAPI raise a validation error, which app/main.py turns into a 400.
"""

import re
from datetime import time

from pydantic import BaseModel, Field, field_validator

# Example: AA:BB:CC:DD:EE:FF or aa-bb-cc-dd-ee-ff
MAC_PATTERN = re.compile(r"^[0-9A-Fa-f]{2}([:-][0-9A-Fa-f]{2}){5}$")

DEVICE_TYPES = ["laptop", "desktop", "phone", "tablet", "printer", "server", "other"]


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


# ---------- Labs and subnets ----------

class LabIn(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    building: str = Field(default="", max_length=100)
    description: str = Field(default="", max_length=1000)


class SubnetIn(BaseModel):
    lab_id: int
    cidr: str = Field(min_length=9, max_length=18, examples=["10.10.1.0/24"])
    gateway: str = Field(min_length=7, max_length=15, examples=["10.10.1.1"])
    description: str = Field(default="", max_length=1000)


class SubnetUpdate(BaseModel):
    """PATCH: only the fields you send are changed. The CIDR itself cannot change."""
    gateway: str | None = Field(default=None, min_length=7, max_length=15)
    description: str | None = Field(default=None, max_length=1000)


class ReserveIn(BaseModel):
    ip: str = Field(min_length=7, max_length=15)
    note: str = Field(min_length=2, max_length=500)


# ---------- Devices and IP requests ----------

class DeviceIn(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    device_type: str
    mac: str = Field(examples=["AA:BB:CC:DD:EE:FF"])

    @field_validator("device_type")
    @classmethod
    def type_is_known(cls, value):
        value = value.strip().lower()
        if value not in DEVICE_TYPES:
            raise ValueError("must be one of: " + ", ".join(DEVICE_TYPES))
        return value

    @field_validator("mac")
    @classmethod
    def mac_is_valid(cls, value):
        value = value.strip()
        if not MAC_PATTERN.match(value):
            raise ValueError("must look like AA:BB:CC:DD:EE:FF")
        # Save every MAC in the same style: upper case with colons.
        return value.upper().replace("-", ":")


class IpRequestIn(BaseModel):
    device_id: int
    lab_id: int
    reason: str = Field(default="", max_length=500)


class RejectIn(BaseModel):
    note: str = Field(min_length=2, max_length=500)
