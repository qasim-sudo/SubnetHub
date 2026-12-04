"""Database connection: the SQLAlchemy engine, sessions and the Base class for tables."""

from sqlalchemy import create_engine, select
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import DATABASE_URL

# connect_timeout: give up after 3 seconds if PostgreSQL is down, so the API never hangs.
# pool_pre_ping: test old connections before using them (needed after a DB restart).
engine = create_engine(
    DATABASE_URL,
    connect_args={"connect_timeout": 3},
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    """Parent class of every table in app/models.py."""
    pass


def get_db():
    """Give one database session to a request and close it afterwards."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database(db_engine):
    """Return True if the database answers a simple query, otherwise False."""
    try:
        with db_engine.connect() as connection:
            connection.execute(select(1))
        return True
    except Exception:
        return False
