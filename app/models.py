"""All database tables (SQLAlchemy ORM models).

We never write SQL by joining strings; SQLAlchemy builds safe queries for us.
"""

from datetime import datetime, time, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, Time, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def utc_now():
    """Current time in UTC. Saved with every new row."""
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True)
    # Only the bcrypt hash is stored, never the password itself.
    password_hash: Mapped[str] = mapped_column(String(100))
    role: Mapped[str] = mapped_column(String(10), default="user")  # "user" or "admin"
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Lab(Base):
    __tablename__ = "labs"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    building: Mapped[str] = mapped_column(String(100), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Subnet(Base):
    __tablename__ = "subnets"

    id: Mapped[int] = mapped_column(primary_key=True)
    # unique=True: each lab has at most one subnet.
    lab_id: Mapped[int] = mapped_column(ForeignKey("labs.id"), unique=True)
    cidr: Mapped[str] = mapped_column(String(18), unique=True)  # for example 10.10.1.0/24
    gateway: Mapped[str] = mapped_column(String(15))
    description: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    name: Mapped[str] = mapped_column(String(100))
    device_type: Mapped[str] = mapped_column(String(20))
    # The MAC address encrypted with Fernet. The plain MAC is never stored.
    mac_encrypted: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class IpRequest(Base):
    __tablename__ = "ip_requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id"))
    lab_id: Mapped[int] = mapped_column(ForeignKey("labs.id"))
    requested_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    reason: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(10), default="pending")  # pending/approved/rejected
    admin_note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    decided_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)


class IpAllocation(Base):
    """IPs that are in use right now. Releasing an IP deletes its row here."""
    __tablename__ = "ip_allocations"
    # The same IP can never be given twice in one subnet. The database itself checks this.
    __table_args__ = (UniqueConstraint("subnet_id", "ip_address"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    subnet_id: Mapped[int] = mapped_column(ForeignKey("subnets.id"))
    ip_address: Mapped[str] = mapped_column(String(15))
    # Empty (NULL) for reserved addresses such as a printer.
    device_id: Mapped[int | None] = mapped_column(ForeignKey("devices.id"), nullable=True)
    kind: Mapped[str] = mapped_column(String(10))  # "device" or "reserved"
    note: Mapped[str] = mapped_column(Text, default="")
    allocated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    allocated_by: Mapped[int] = mapped_column(ForeignKey("users.id"))


class AllocationHistory(Base):
    """A permanent record of every allocate, release, reserve and unreserve."""
    __tablename__ = "allocation_history"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Plain numbers, no foreign keys: the history must stay even after a subnet
    # or device is deleted.
    subnet_id: Mapped[int] = mapped_column(Integer)
    ip_address: Mapped[str] = mapped_column(String(15))
    device_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    action: Mapped[str] = mapped_column(String(12))  # allocated/released/reserved/unreserved
    done_by: Mapped[int] = mapped_column(Integer)
    note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
