"""Creates an admin account. Asks for the email and password; nothing is hardcoded.

Run:  uv run python -m scripts.create_admin
"""

from getpass import getpass

from sqlalchemy import select

from app.database import SessionLocal
from app.models import User
from app.schemas import RegisterIn
from app.security import hash_password


def main():
    full_name = input("Admin full name: ").strip()
    email = input("Admin email: ").strip().lower()
    # getpass hides what you type.
    password = getpass("Admin password (min 8 characters): ")
    password_again = getpass("Type the password again: ")
    if password != password_again:
        print("Passwords do not match.")
        raise SystemExit(1)

    # Reuse the same checks as the register route.
    try:
        checked = RegisterIn(full_name=full_name, email=email, password=password)
    except ValueError as problem:
        print("Invalid input:")
        print(problem)
        raise SystemExit(1)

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


if __name__ == "__main__":
    main()
