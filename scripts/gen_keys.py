"""Prints a new JWT secret and Fernet key. Paste them into your .env file.

Run:  uv run python -m scripts.gen_keys
"""

import secrets

from cryptography.fernet import Fernet


def main():
    jwt_secret = secrets.token_urlsafe(32)
    fernet_key = Fernet.generate_key().decode("utf-8")
    print("# Paste these two lines into .env (keep them secret, never commit them):")
    print("JWT_SECRET=" + jwt_secret)
    print("FERNET_KEY=" + fernet_key)
    print("# Warning: if you change FERNET_KEY later, MACs saved with the old key can no longer be read.")


if __name__ == "__main__":
    main()
