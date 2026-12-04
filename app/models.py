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
<<<<<<< HEAD


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True)
    # Only the bcrypt hash is stored, never the password itself.
    password_hash: Mapped[str] = mapped_column(String(100))
    role: Mapped[str] = mapped_column(String(10), default="user")  # "user" or "admin"
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
=======
>>>>>>> 292a68b961170d2174b0fccdb565ad2e60b83501
