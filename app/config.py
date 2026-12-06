"""Loads settings from the .env file with python-dotenv.

The app stops with a clear message if a required setting is missing.
"""

import os
import sys

from cryptography.fernet import Fernet
from dotenv import load_dotenv

# Read .env into the environment. Values already set in the environment win.
load_dotenv()

REQUIRED_SETTINGS = ["DATABASE_URL", "JWT_SECRET", "FERNET_KEY", "SERVER_IP"]


def stop_with_message(message):
    """Print a clear message and stop the program (no traceback)."""
    print("CONFIG ERROR: " + message, file=sys.stderr)
    print("Copy .env.example to .env and fill in the values.", file=sys.stderr)
    sys.exit(1)


def check_required_settings():
    for name in REQUIRED_SETTINGS:
        value = os.environ.get(name, "").strip()
        if value == "":
            stop_with_message(name + " is missing in .env")


def check_fernet_key(key):
    try:
        Fernet(key)
    except ValueError:
        stop_with_message("FERNET_KEY is not a valid key. Make one with: uv run python -m scripts.setup_db keys")


check_required_settings()

DATABASE_URL = os.environ["DATABASE_URL"]
JWT_SECRET = os.environ["JWT_SECRET"]
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = int(os.environ.get("JWT_EXPIRE_MINUTES", "30"))
FERNET_KEY = os.environ["FERNET_KEY"]
SERVER_IP = os.environ["SERVER_IP"]
TIMEZONE = os.environ.get("TIMEZONE", "Asia/Karachi")

# "true" turns on the Secure cookie flag (only for HTTPS, Phase 3).
COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "false").strip().lower() == "true"
COOKIE_NAME = "access_token"

check_fernet_key(FERNET_KEY)
if JWT_EXPIRE_MINUTES < 15 or JWT_EXPIRE_MINUTES > 30:
    stop_with_message("JWT_EXPIRE_MINUTES must be between 15 and 30")
