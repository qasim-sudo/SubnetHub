"""Tests for devices: MAC validation, Fernet encryption at rest, owner checks."""

from sqlalchemy import select

from app.models import Device


def add_device(test_client, name="My laptop", mac="aa-bb-cc-dd-ee-ff"):
    body = {"name": name, "device_type": "laptop", "mac": mac}
    return test_client.post("/api/v1/devices", json=body)


def test_mac_is_encrypted_in_db_and_decrypted_by_api(user_client, db):
    response = add_device(user_client)
    assert response.status_code == 201
    data = response.json()["data"]
    # The API normalizes the MAC and returns it in plain text.
    assert data["mac"] == "AA:BB:CC:DD:EE:FF"

    device = db.scalars(select(Device).where(Device.id == data["id"])).first()
    # The raw database column is a Fernet token, not the MAC.
    assert "AA:BB:CC" not in device.mac_encrypted
    assert device.mac_encrypted.startswith("gAAAA")


def test_bad_mac_and_type_give_400(user_client):
    assert add_device(user_client, mac="12:34").status_code == 400
    assert add_device(user_client, mac="GG:BB:CC:DD:EE:FF").status_code == 400
    bad_type = user_client.post("/api/v1/devices", json={"name": "x1", "device_type": "toaster",
                                                         "mac": "AA:BB:CC:DD:EE:FF"})
    assert bad_type.status_code == 400


def test_devices_need_login(client):
    assert client.get("/api/v1/devices").status_code == 401


def test_users_see_only_own_devices_admin_sees_all(user_client, other_user_client, admin_client):
    add_device(user_client, "User laptop")
    other_id = add_device(other_user_client, "Other laptop").json()["data"]["id"]

    mine = user_client.get("/api/v1/devices").json()["data"]
    assert len(mine) == 1
    assert mine[0]["name"] == "User laptop"

    assert len(admin_client.get("/api/v1/devices").json()["data"]) == 2

    # Someone else's device: 403. Missing device: 404.
    assert user_client.get("/api/v1/devices/" + str(other_id)).status_code == 403
    assert admin_client.get("/api/v1/devices/" + str(other_id)).status_code == 200
    assert user_client.get("/api/v1/devices/999999").status_code == 404


def test_delete_device(user_client, other_user_client):
    device_id = add_device(user_client).json()["data"]["id"]
    url = "/api/v1/devices/" + str(device_id)
    assert other_user_client.delete(url).status_code == 403
    assert user_client.delete(url).status_code == 200
    assert user_client.get(url).status_code == 404
