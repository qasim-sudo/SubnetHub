"""Creates all database tables that do not exist yet.

Run:  uv run python -m scripts.init_db
"""

from app import models  # noqa: F401  (importing the models registers the tables with Base)
from app.database import Base, check_database, engine


def main():
    if not check_database(engine):
        print("Cannot reach the database. Is it running?  docker compose up -d db")
        raise SystemExit(1)
    Base.metadata.create_all(engine)
    print("Tables are ready:")
    for table_name in Base.metadata.tables:
        print("  - " + table_name)


if __name__ == "__main__":
    main()
