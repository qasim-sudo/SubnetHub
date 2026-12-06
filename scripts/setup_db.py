"""Setup helper: make secret keys, create the tables, create an admin.

Run from the repo root:
  uv run python -m scripts.setup_db keys     # print a new JWT_SECRET and FERNET_KEY for .env
  uv run python -m scripts.setup_db tables   # create all tables in the database
  uv run python -m scripts.setup_db admin    # create an admin (asks for email and password)
"""

import secrets
import sys
from getpass import getpass

from cryptography.fernet import Fernet

COMMANDS = ["keys", "tables", "admin"]


def make_keys():
    jwt_secret = secrets.token_urlsafe(32)
    fernet_key = Fernet.generate_key().decode("utf-8")
    print("# Paste these two lines into .env (keep them secret, never commit them):")
    print("JWT_SECRET=" + jwt_secret)
    print("FERNET_KEY=" + fernet_key)
    print("# Warning: if you change FERNET_KEY later, MACs saved with the old key can no longer be read.")


def create_tables():
    # The app is imported here and not at the top, because "keys" must work
    # before .env has real values (the app refuses to start without them).
    from app import models  # noqa: F401  (importing the models registers the tables)
    from app.database import Base, check_database, engine

    if not check_database(engine):
        print("Cannot reach the database. Is PostgreSQL running and is DATABASE_URL in .env right?")
        sys.exit(1)
    Base.metadata.create_all(engine)
    print("Tables are ready:")
    for table_name in Base.metadata.tables:
        print("  - " + table_name)


def ask_admin_details():
    """Ask for the admin's name, email and password, and check them like the register route does."""
    from app.schemas import RegisterIn

    full_name = input("Admin full name: ").strip()
    email = input("Admin email: ").strip().lower()
    # getpass hides what you type.
    password = getpass("Admin password (min 8 characters): ")
    password_again = getpass("Type the password again: ")
    if password != password_again:
        print("Passwords do not match.")
        sys.exit(1)
    try:
        return RegisterIn(full_name=full_name, email=email, password=password)
    except ValueError as problem:
        print("Invalid input:")
        print(problem)
        sys.exit(1)


def create_admin():
    from sqlalchemy import select

    from app.database import SessionLocal
    from app.models import User
    from app.security import hash_password

    checked = ask_admin_details()
    db = SessionLocal()
    try:
        existing = db.scalars(select(User).where(User.email == checked.email)).first()
        if existing is not None:
            existing.role = "admin"
            db.commit()
            print(checked.email + " already existed and is now an admin.")
            return
        admin = User(full_name=checked.full_name, email=checked.email,
                     password_hash=hash_password(checked.password), role="admin")
        db.add(admin)
        db.commit()
        print("Admin " + checked.email + " created.")
    finally:
        db.close()


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS:
        print("Usage: uv run python -m scripts.setup_db keys|tables|admin")
        sys.exit(1)
    command = sys.argv[1]
    if command == "keys":
        make_keys()
    elif command == "tables":
        create_tables()
    else:
        create_admin()


if __name__ == "__main__":
    main()
