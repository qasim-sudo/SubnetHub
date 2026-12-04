"""Shared pytest setup: a real PostgreSQL test database (subnethub_test) and helpers.

The tests never touch the normal database. Every test starts with empty tables.
"""

import os

import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

TEST_DB_NAME = "subnethub_test"


def prepare_test_database():
    """Make a fresh, empty subnethub_test database and point DATABASE_URL at it."""
    load_dotenv()
    main_url = make_url(os.environ["DATABASE_URL"])
    test_url = main_url.set(database=TEST_DB_NAME)

    # DROP/CREATE DATABASE cannot run inside a transaction, so we use AUTOCOMMIT.
    # Fixed SQL text: no user input is ever joined into it.
    admin_engine = create_engine(main_url, isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as connection:
        connection.execute(text("DROP DATABASE IF EXISTS subnethub_test"))
        connection.execute(text("CREATE DATABASE subnethub_test"))
    admin_engine.dispose()

    # The app reads DATABASE_URL when it is imported, so set it before importing the app.
    os.environ["DATABASE_URL"] = test_url.render_as_string(hide_password=False)


prepare_test_database()

from app import models  # noqa: E402  (must come after DATABASE_URL is changed)
from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402

Base.metadata.create_all(engine)


@pytest.fixture(autouse=True)
def empty_tables():
    """Delete all rows before each test, children before parents."""
    db = SessionLocal()
    for table in reversed(Base.metadata.sorted_tables):
        db.execute(table.delete())
    db.commit()
    db.close()


@pytest.fixture
def db():
    session = SessionLocal()
    yield session
    session.close()


@pytest.fixture
def make_client():
    """Returns a function that makes a test client which looks like it comes from `ip`."""
    def make(ip="127.0.0.1"):
        # client=(ip, port) sets request.client.host inside the app.
        return TestClient(app, client=(ip, 50000), raise_server_exceptions=False)
    return make


@pytest.fixture
def client(make_client):
    return make_client("127.0.0.1")
