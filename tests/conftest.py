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
<<<<<<< HEAD


# ---------- Helpers for logged-in tests ----------

TEST_PASSWORD = "password123"


@pytest.fixture
def create_user():
    """Returns a function that saves a user straight into the test database."""
    from app.security import hash_password

    def create(email, role="user", password=TEST_PASSWORD):
        session = SessionLocal()
        user = models.User(full_name="Test " + role, email=email,
                           password_hash=hash_password(password), role=role)
        session.add(user)
        session.commit()
        user_id = user.id
        session.close()
        return user_id
    return create


def login(test_client, email, password=TEST_PASSWORD):
    response = test_client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return response


@pytest.fixture
def log_in():
    """Gives tests the login() helper above."""
    return login


@pytest.fixture
def user_client(make_client, create_user):
    create_user("user@test.com")
    test_client = make_client("127.0.0.1")
    login(test_client, "user@test.com")
    return test_client


@pytest.fixture
def other_user_client(make_client, create_user):
    create_user("other@test.com")
    test_client = make_client("127.0.0.1")
    login(test_client, "other@test.com")
    return test_client


@pytest.fixture
def admin_client(make_client, create_user):
    create_user("admin@test.com", role="admin")
    test_client = make_client("127.0.0.1")
    login(test_client, "admin@test.com")
    return test_client
=======
>>>>>>> 292a68b961170d2174b0fccdb565ad2e60b83501
