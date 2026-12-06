"""Tests for subnet math (app/subnet_math.py) and the labs and subnets routes."""

import pytest

from app import subnet_math


# ---------- Subnet math, no database needed ----------

def test_subnet_details_for_a_24():
    details = subnet_math.subnet_details("10.10.1.0/24", "10.10.1.1", 0)
    assert details["network_address"] == "10.10.1.0"
    assert details["broadcast_address"] == "10.10.1.255"
    assert details["netmask"] == "255.255.255.0"
    assert details["first_usable"] == "10.10.1.1"
    assert details["last_usable"] == "10.10.1.254"
    assert details["total_usable"] == 254
    assert details["free"] == 253  # minus the gateway


def test_subnet_details_for_a_28():
    details = subnet_math.subnet_details("10.10.4.0/28", "10.10.4.1", 3)
    assert details["broadcast_address"] == "10.10.4.15"
    assert details["total_usable"] == 14
    assert details["free"] == 14 - 1 - 3


def test_cidr_with_host_bits_is_rejected_with_hint():
    with pytest.raises(ValueError) as problem:
        subnet_math.parse_subnet_cidr("192.168.1.5/24")
    assert "192.168.1.0/24" in str(problem.value)


def test_prefix_limits():
    with pytest.raises(ValueError):
        subnet_math.parse_subnet_cidr("10.0.0.0/8")
    with pytest.raises(ValueError):
        subnet_math.parse_subnet_cidr("10.0.0.0/31")
    assert str(subnet_math.parse_subnet_cidr("10.0.0.0/30")) == "10.0.0.0/30"


def test_gateway_checks():
    network = subnet_math.parse_subnet_cidr("10.10.1.0/24")
    subnet_math.check_host_in_network(network, "10.10.1.1")
    with pytest.raises(ValueError):
        subnet_math.check_host_in_network(network, "10.10.2.1")  # outside
    with pytest.raises(ValueError):
        subnet_math.check_host_in_network(network, "10.10.1.0")  # network address
    with pytest.raises(ValueError):
        subnet_math.check_host_in_network(network, "10.10.1.255")  # broadcast address


def test_overlap_found():
    network = subnet_math.parse_subnet_cidr("10.10.1.128/25")
    assert subnet_math.find_overlap(network, ["10.10.2.0/24", "10.10.1.0/24"]) == "10.10.1.0/24"
    assert subnet_math.find_overlap(network, ["10.10.2.0/24"]) is None


def test_next_free_ip_skips_gateway_and_used():
    used = {"10.10.1.2", "10.10.1.3"}
    assert subnet_math.find_next_free_ip("10.10.1.0/24", "10.10.1.1", used) == "10.10.1.4"


def test_next_free_ip_none_when_full():
    # A /30 has 2 usable hosts: .1 (gateway) and .2.
    assert subnet_math.find_next_free_ip("10.0.0.0/30", "10.0.0.1", {"10.0.0.2"}) is None


# ---------- Labs and subnets routes ----------

def create_lab(admin_client, name="Lab 1 Networks"):
    response = admin_client.post("/api/v1/labs", json={"name": name, "building": "Block A"})
    assert response.status_code == 201
    return response.json()["data"]["id"]


def create_subnet(admin_client, lab_id, cidr, gateway):
    body = {"lab_id": lab_id, "cidr": cidr, "gateway": gateway}
    return admin_client.post("/api/v1/subnets", json=body)


def test_admin_route_gives_401_when_logged_out(client):
    response = client.post("/api/v1/labs", json={"name": "Lab X"})
    assert response.status_code == 401


def test_admin_route_gives_403_for_normal_user(user_client):
    response = user_client.post("/api/v1/labs", json={"name": "Lab X"})
    assert response.status_code == 403
    assert response.json()["error"]["message"] == "Admins only"


def test_lab_crud(admin_client, user_client):
    lab_id = create_lab(admin_client)
    assert user_client.get("/api/v1/labs").status_code == 200
    assert user_client.get("/api/v1/labs/" + str(lab_id)).json()["data"]["name"] == "Lab 1 Networks"

    response = admin_client.put("/api/v1/labs/" + str(lab_id), json={"name": "Lab 1 Renamed"})
    assert response.status_code == 200
    assert response.json()["data"]["name"] == "Lab 1 Renamed"

    assert admin_client.delete("/api/v1/labs/" + str(lab_id)).status_code == 200
    assert admin_client.get("/api/v1/labs/" + str(lab_id)).status_code == 404


def test_duplicate_lab_name_gives_400(admin_client):
    create_lab(admin_client)
    response = admin_client.post("/api/v1/labs", json={"name": "Lab 1 Networks"})
    assert response.status_code == 400


def test_create_subnet_and_details(admin_client):
    lab_id = create_lab(admin_client)
    response = create_subnet(admin_client, lab_id, "10.10.1.0/24", "10.10.1.1")
    assert response.status_code == 201
    subnet_id = response.json()["data"]["id"]

    data = admin_client.get("/api/v1/subnets/" + str(subnet_id)).json()["data"]
    assert data["cidr"] == "10.10.1.0/24"
    assert data["broadcast_address"] == "10.10.1.255"
    assert data["total_usable"] == 254
    assert data["free"] == 253


def test_subnet_validation_errors(admin_client):
    lab_id = create_lab(admin_client)
    host_bits = create_subnet(admin_client, lab_id, "192.168.1.5/24", "192.168.1.1")
    assert host_bits.status_code == 400
    assert "Did you mean 192.168.1.0/24" in host_bits.json()["error"]["message"]

    gateway_outside = create_subnet(admin_client, lab_id, "10.10.1.0/24", "10.10.2.1")
    assert gateway_outside.status_code == 400
    assert "Gateway" in gateway_outside.json()["error"]["message"]

    assert create_subnet(admin_client, lab_id, "10.10.1.0/24", "10.10.1.255").status_code == 400
    assert create_subnet(admin_client, lab_id, "10.0.0.0/8", "10.0.0.1").status_code == 400
    assert create_subnet(admin_client, lab_id, "not-a-cidr", "10.0.0.1").status_code == 400
    assert create_subnet(admin_client, 999999, "10.10.1.0/24", "10.10.1.1").status_code == 404


def test_overlapping_subnet_is_rejected(admin_client):
    first_lab = create_lab(admin_client, "Lab A")
    second_lab = create_lab(admin_client, "Lab B")
    assert create_subnet(admin_client, first_lab, "10.10.0.0/16", "10.10.0.1").status_code == 201
    response = create_subnet(admin_client, second_lab, "10.10.5.0/24", "10.10.5.1")
    assert response.status_code == 400
    assert "overlaps" in response.json()["error"]["message"]


def test_one_subnet_per_lab(admin_client):
    lab_id = create_lab(admin_client)
    assert create_subnet(admin_client, lab_id, "10.10.1.0/24", "10.10.1.1").status_code == 201
    assert create_subnet(admin_client, lab_id, "10.10.2.0/24", "10.10.2.1").status_code == 400


def test_patch_and_delete_subnet(admin_client):
    lab_id = create_lab(admin_client)
    subnet_id = create_subnet(admin_client, lab_id, "10.10.1.0/24", "10.10.1.1").json()["data"]["id"]
    url = "/api/v1/subnets/" + str(subnet_id)

    response = admin_client.patch(url, json={"gateway": "10.10.1.254", "description": "new"})
    assert response.status_code == 200
    assert response.json()["data"]["gateway"] == "10.10.1.254"
    assert admin_client.patch(url, json={"gateway": "10.20.1.1"}).status_code == 400

    # The lab cannot be deleted while it has a subnet.
    assert admin_client.delete("/api/v1/labs/" + str(lab_id)).status_code == 400
    assert admin_client.delete(url).status_code == 200
    assert admin_client.get(url).status_code == 404
