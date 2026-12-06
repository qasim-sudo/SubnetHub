"""Tests for approve (next free IP), subnet full, release and reuse of an IP."""


def make_lab(admin_client, name, cidr, gateway):
    lab_id = admin_client.post("/api/v1/labs", json={"name": name}).json()["data"]["id"]
    subnet = admin_client.post("/api/v1/subnets", json={"lab_id": lab_id, "cidr": cidr, "gateway": gateway})
    return lab_id, subnet.json()["data"]["id"]


def request_ip(user_client, lab_id, mac):
    device = user_client.post("/api/v1/devices", json={"name": "Device " + mac[-2:],
                                                       "device_type": "laptop", "mac": mac})
    device_id = device.json()["data"]["id"]
    response = user_client.post("/api/v1/ip-requests", json={"device_id": device_id, "lab_id": lab_id})
    return device_id, response.json()["data"]["id"]


def approve(admin_client, request_id):
    return admin_client.patch("/api/v1/ip-requests/" + str(request_id) + "/approve")


def test_approve_gives_next_free_ip_and_skips_gateway(admin_client, user_client):
    lab_id, subnet_id = make_lab(admin_client, "Lab 1", "10.10.1.0/24", "10.10.1.1")
    first_device, first_request = request_ip(user_client, lab_id, "AA:BB:CC:DD:EE:01")
    second_device, second_request = request_ip(user_client, lab_id, "AA:BB:CC:DD:EE:02")

    response = approve(admin_client, first_request)
    assert response.status_code == 200
    # .1 is the gateway, so the first device gets .2 and the next one .3
    assert response.json()["data"]["ip_address"] == "10.10.1.2"
    assert approve(admin_client, second_request).json()["data"]["ip_address"] == "10.10.1.3"

    device = user_client.get("/api/v1/devices/" + str(first_device)).json()["data"]
    assert device["ip_address"] == "10.10.1.2"
    details = admin_client.get("/api/v1/subnets/" + str(subnet_id)).json()["data"]
    assert details["used"] == 2
    assert details["free"] == 254 - 1 - 2


def test_approve_only_by_admin_and_only_once(admin_client, user_client):
    lab_id, subnet_id = make_lab(admin_client, "Lab 1", "10.10.1.0/24", "10.10.1.1")
    device_id, request_id = request_ip(user_client, lab_id, "AA:BB:CC:DD:EE:01")
    assert approve(user_client, request_id).status_code == 403
    assert approve(admin_client, request_id).status_code == 200
    assert approve(admin_client, request_id).status_code == 400
    assert approve(admin_client, 999999).status_code == 404

    # A device that already has an IP cannot ask again.
    again = user_client.post("/api/v1/ip-requests", json={"device_id": device_id, "lab_id": lab_id})
    assert again.status_code == 400


def test_lab_without_subnet_gives_400(admin_client, user_client):
    lab_id = admin_client.post("/api/v1/labs", json={"name": "Empty lab"}).json()["data"]["id"]
    device_id, request_id = request_ip(user_client, lab_id, "AA:BB:CC:DD:EE:01")
    response = approve(admin_client, request_id)
    assert response.status_code == 400
    assert "no subnet" in response.json()["error"]["message"]


def test_full_subnet_gives_400(admin_client, user_client):
    # /30: two usable hosts, .1 is the gateway, so only .2 can be given out.
    lab_id, subnet_id = make_lab(admin_client, "Tiny lab", "10.0.0.0/30", "10.0.0.1")
    first_device, first_request = request_ip(user_client, lab_id, "AA:BB:CC:DD:EE:01")
    second_device, second_request = request_ip(user_client, lab_id, "AA:BB:CC:DD:EE:02")
    assert approve(admin_client, first_request).json()["data"]["ip_address"] == "10.0.0.2"
    response = approve(admin_client, second_request)
    assert response.status_code == 400
    assert "full" in response.json()["error"]["message"]


def test_release_then_ip_is_reused(admin_client, user_client, other_user_client):
    lab_id, subnet_id = make_lab(admin_client, "Lab 1", "10.10.1.0/24", "10.10.1.1")
    first_device, first_request = request_ip(user_client, lab_id, "AA:BB:CC:DD:EE:01")
    allocation = approve(admin_client, first_request).json()["data"]
    assert allocation["ip_address"] == "10.10.1.2"

    release_url = "/api/v1/allocations/" + str(allocation["id"]) + "/release"
    assert other_user_client.post(release_url).status_code == 403
    assert user_client.post(release_url).status_code == 200
    assert user_client.post(release_url).status_code == 404
    assert user_client.get("/api/v1/allocations").json()["data"] == []

    # The same IP goes to the next device.
    second_device, second_request = request_ip(user_client, lab_id, "AA:BB:CC:DD:EE:02")
    assert approve(admin_client, second_request).json()["data"]["ip_address"] == "10.10.1.2"


def test_allocations_list_by_role(admin_client, user_client, other_user_client):
    lab_id, subnet_id = make_lab(admin_client, "Lab 1", "10.10.1.0/24", "10.10.1.1")
    first_device, first_request = request_ip(user_client, lab_id, "AA:BB:CC:DD:EE:01")
    second_device, second_request = request_ip(other_user_client, lab_id, "AA:BB:CC:DD:EE:02")
    approve(admin_client, first_request)
    approve(admin_client, second_request)

    assert len(user_client.get("/api/v1/allocations").json()["data"]) == 1
    assert len(other_user_client.get("/api/v1/allocations").json()["data"]) == 1
    assert len(admin_client.get("/api/v1/allocations").json()["data"]) == 2
    assert user_client.get("/api/v1/allocations").status_code == 200


def test_subnet_and_device_with_ip_cannot_be_deleted(admin_client, user_client):
    lab_id, subnet_id = make_lab(admin_client, "Lab 1", "10.10.1.0/24", "10.10.1.1")
    device_id, request_id = request_ip(user_client, lab_id, "AA:BB:CC:DD:EE:01")
    allocation_id = approve(admin_client, request_id).json()["data"]["id"]

    assert user_client.delete("/api/v1/devices/" + str(device_id)).status_code == 400
    assert admin_client.delete("/api/v1/subnets/" + str(subnet_id)).status_code == 400
    # A new gateway cannot be an IP that a device already has.
    assert admin_client.patch("/api/v1/subnets/" + str(subnet_id), json={"gateway": "10.10.1.2"}).status_code == 400

    user_client.post("/api/v1/allocations/" + str(allocation_id) + "/release")
    assert user_client.delete("/api/v1/devices/" + str(device_id)).status_code == 200
    assert admin_client.delete("/api/v1/subnets/" + str(subnet_id)).status_code == 200
    assert admin_client.delete("/api/v1/labs/" + str(lab_id)).status_code == 200
