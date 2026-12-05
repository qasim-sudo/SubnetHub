"""Tests for IP requests: create, list, filter and reject."""


def setup_lab_and_device(admin_client, user_client):
    """Admin makes a lab with a subnet, the user adds a device. Returns (lab_id, device_id)."""
    lab_id = admin_client.post("/api/v1/labs", json={"name": "Lab 1 Networks"}).json()["data"]["id"]
    admin_client.post("/api/v1/subnets", json={"lab_id": lab_id, "cidr": "10.10.1.0/24",
                                               "gateway": "10.10.1.1"})
    device = user_client.post("/api/v1/devices", json={"name": "Laptop", "device_type": "laptop",
                                                       "mac": "AA:BB:CC:DD:EE:01"})
    return lab_id, device.json()["data"]["id"]


def make_request(test_client, device_id, lab_id):
    body = {"device_id": device_id, "lab_id": lab_id, "reason": "For lab work"}
    return test_client.post("/api/v1/ip-requests", json=body)


def test_create_request(admin_client, user_client):
    lab_id, device_id = setup_lab_and_device(admin_client, user_client)
    response = make_request(user_client, device_id, lab_id)
    assert response.status_code == 201
    assert response.json()["data"]["status"] == "pending"


def test_second_pending_request_gives_400(admin_client, user_client):
    lab_id, device_id = setup_lab_and_device(admin_client, user_client)
    make_request(user_client, device_id, lab_id)
    response = make_request(user_client, device_id, lab_id)
    assert response.status_code == 400
    assert "pending" in response.json()["error"]["message"]


def test_cannot_request_for_someone_elses_device(admin_client, user_client, other_user_client):
    lab_id, device_id = setup_lab_and_device(admin_client, user_client)
    assert make_request(other_user_client, device_id, lab_id).status_code == 403
    assert make_request(user_client, 999999, lab_id).status_code == 404
    assert make_request(user_client, device_id, 999999).status_code == 404


def test_list_requests_by_role_and_status(admin_client, user_client, other_user_client):
    lab_id, device_id = setup_lab_and_device(admin_client, user_client)
    make_request(user_client, device_id, lab_id)

    assert len(user_client.get("/api/v1/ip-requests").json()["data"]) == 1
    assert len(other_user_client.get("/api/v1/ip-requests").json()["data"]) == 0
    assert len(admin_client.get("/api/v1/ip-requests?status=pending").json()["data"]) == 1
    assert len(admin_client.get("/api/v1/ip-requests?status=rejected").json()["data"]) == 0
    assert admin_client.get("/api/v1/ip-requests?status=banana").status_code == 400


def test_reject_request(admin_client, user_client):
    lab_id, device_id = setup_lab_and_device(admin_client, user_client)
    request_id = make_request(user_client, device_id, lab_id).json()["data"]["id"]
    url = "/api/v1/ip-requests/" + str(request_id) + "/reject"

    assert user_client.patch(url, json={"note": "no"}).status_code == 403
    response = admin_client.patch(url, json={"note": "Lab is closed this week"})
    assert response.status_code == 200
    assert response.json()["data"]["status"] == "rejected"
    assert response.json()["data"]["admin_note"] == "Lab is closed this week"

    # Already decided: cannot reject again.
    assert admin_client.patch(url, json={"note": "again"}).status_code == 400
    # After a rejection the user may ask again.
    assert make_request(user_client, device_id, lab_id).status_code == 201


def test_device_with_old_requests_can_be_deleted(admin_client, user_client):
    lab_id, device_id = setup_lab_and_device(admin_client, user_client)
    request_id = make_request(user_client, device_id, lab_id).json()["data"]["id"]
    admin_client.patch("/api/v1/ip-requests/" + str(request_id) + "/reject", json={"note": "no"})
    assert user_client.delete("/api/v1/devices/" + str(device_id)).status_code == 200
    # With the device and its requests gone, the lab's subnet and the lab can be deleted too.
    assert admin_client.get("/api/v1/ip-requests").json()["data"] == []
