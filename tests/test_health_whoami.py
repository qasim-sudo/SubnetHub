"""Tests for GET /health and GET /whoami."""

from sqlalchemy import create_engine

from app.config import SERVER_IP
from app.database import check_database


def test_health_with_database_up(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["database"] is True
    assert body["data"]["server_ip"] == SERVER_IP
    assert body["data"]["hostname"] != ""


def test_database_check_is_false_when_database_is_down():
    # Port 1 has no PostgreSQL, like after "sudo systemctl stop postgresql16".
    broken_engine = create_engine("postgresql+psycopg2://nobody:nothing@127.0.0.1:1/none",
                                  connect_args={"connect_timeout": 3})
    assert check_database(broken_engine) is False


def test_whoami_from_this_pc_is_local(make_client):
    response = make_client("127.0.0.1").get("/api/v1/whoami")
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["client_ip"] == "127.0.0.1"
    assert data["connection"] == "local"


def test_whoami_from_own_lan_ip_is_local(make_client):
    data = make_client(SERVER_IP).get("/api/v1/whoami").json()["data"]
    assert data["connection"] == "local"


def test_whoami_from_partner_pc_is_remote(make_client):
    data = make_client("10.10.1.25").get("/api/v1/whoami").json()["data"]
    assert data["client_ip"] == "10.10.1.25"
    assert data["connection"] == "remote"


def test_whoami_ignores_x_forwarded_for(make_client):
    # A fake header must not change what the server believes.
    response = make_client("10.10.1.25").get("/api/v1/whoami", headers={"X-Forwarded-For": "127.0.0.1"})
    assert response.json()["data"]["connection"] == "remote"
