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
