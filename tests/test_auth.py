"""Tests for register, login (cookie flags), me, logout, change password and JWT checks."""

from datetime import datetime, timedelta, timezone

import jwt
from sqlalchemy import select

from app.config import JWT_SECRET
from app.models import User

REGISTER_URL = "/api/v1/auth/register"
LOGIN_URL = "/api/v1/auth/login"
ME_URL = "/api/v1/auth/me"


def register(test_client, email="ali@test.com", password="password123"):
    body = {"full_name": "Ali Test", "email": email, "password": password}
    return test_client.post(REGISTER_URL, json=body)


def test_register_creates_user_with_role_user(client, db):
    response = register(client)
    assert response.status_code == 201
    data = response.json()["data"]
    assert data["email"] == "ali@test.com"
    assert data["role"] == "user"
    assert "password_hash" not in data

    # The database keeps only a bcrypt hash.
    user = db.scalars(select(User).where(User.email == "ali@test.com")).first()
    assert user.password_hash.startswith("$2b$")
    assert user.password_hash != "password123"


def test_register_ignores_role_from_client(client):
    body = {"full_name": "Sneaky", "email": "sneaky@test.com", "password": "password123", "role": "admin"}
    response = client.post(REGISTER_URL, json=body)
    assert response.json()["data"]["role"] == "user"


def test_register_same_email_twice_gives_400(client):
    register(client)
    response = register(client, email="ALI@test.com")
    assert response.status_code == 400
    assert response.json()["error"]["message"] == "This email is already registered"


def test_register_bad_input_gives_400(client):
    assert register(client, password="short").status_code == 400
    assert register(client, email="not-an-email").status_code == 400
    assert client.post(REGISTER_URL, json={}).status_code == 400


def test_login_sets_safe_cookie(client):
    register(client)
    response = client.post(LOGIN_URL, json={"email": "ali@test.com", "password": "password123"})
    assert response.status_code == 200
    cookie_header = response.headers["set-cookie"].lower()
    assert "access_token=" in cookie_header
    assert "httponly" in cookie_header
    assert "samesite=strict" in cookie_header
    assert "max-age=1800" in cookie_header
    # The token is only in the cookie, never in the JSON body.
    token = client.cookies.get("access_token")
    assert token not in response.text


def test_login_wrong_password_and_unknown_email_look_the_same(client):
    register(client)
    wrong_password = client.post(LOGIN_URL, json={"email": "ali@test.com", "password": "wrongpass1"})
    unknown_email = client.post(LOGIN_URL, json={"email": "nobody@test.com", "password": "wrongpass1"})
    assert wrong_password.status_code == 401
    assert unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


def test_jwt_is_hs256_with_30_minute_expiry(user_client):
    token = user_client.cookies.get("access_token")
    header = jwt.get_unverified_header(token)
    claims = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    assert header["alg"] == "HS256"
    assert claims["role"] == "user"
    assert claims["exp"] - claims["iat"] == 30 * 60


def test_me_needs_login(client):
    response = client.get(ME_URL)
    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Not logged in"


def test_me_returns_current_user(user_client):
    response = user_client.get(ME_URL)
    assert response.status_code == 200
    assert response.json()["data"]["email"] == "user@test.com"
    assert response.json()["data"]["role"] == "user"


def test_logout_removes_cookie(user_client):
    response = user_client.post("/api/v1/auth/logout")
    assert response.status_code == 200
    assert user_client.get(ME_URL).status_code == 401


def make_token(user_id, secret, minutes):
    now = datetime.now(timezone.utc)
    claims = {"sub": str(user_id), "role": "admin", "iat": now, "exp": now + timedelta(minutes=minutes)}
    return jwt.encode(claims, secret, algorithm="HS256")


def test_expired_token_gives_401(make_client, create_user):
    user_id = create_user("old@test.com")
    test_client = make_client()
    test_client.cookies.set("access_token", make_token(user_id, JWT_SECRET, -5))
    response = test_client.get(ME_URL)
    assert response.status_code == 401
    assert "expired" in response.json()["error"]["message"]


def test_token_signed_with_other_key_gives_401(make_client, create_user):
    user_id = create_user("fake@test.com")
    test_client = make_client()
    test_client.cookies.set("access_token", make_token(user_id, "attacker-secret-attacker-secret!", 30))
    assert test_client.get(ME_URL).status_code == 401


def test_tampered_token_gives_401(user_client):
    token = user_client.cookies.get("access_token")
    # Change one character in the signature part.
    last_char = token[-1]
    if last_char == "A":
        new_char = "B"
    else:
        new_char = "A"
    user_client.cookies.set("access_token", token[:-1] + new_char)
    assert user_client.get(ME_URL).status_code == 401


def test_change_password(make_client, log_in):
    test_client = make_client()
    register(test_client)
    log_in(test_client, "ali@test.com", "password123")

    wrong = test_client.put("/api/v1/auth/password",
                            json={"old_password": "wrongpass1", "new_password": "newpassword1"})
    assert wrong.status_code == 400

    right = test_client.put("/api/v1/auth/password",
                            json={"old_password": "password123", "new_password": "newpassword1"})
    assert right.status_code == 200

    fresh_client = make_client()
    old_login = fresh_client.post(LOGIN_URL, json={"email": "ali@test.com", "password": "password123"})
    assert old_login.status_code == 401
    log_in(fresh_client, "ali@test.com", "newpassword1")


def test_change_password_needs_login(client):
    response = client.put("/api/v1/auth/password", json={"old_password": "a", "new_password": "bbbbbbbb"})
    assert response.status_code == 401
