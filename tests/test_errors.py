"""Tests for the one JSON error format: 400 instead of 422, 404 and a safe 500."""

from pydantic import BaseModel

from app.main import app


class Example(BaseModel):
    count: int


def crash():
    raise RuntimeError("secret internal detail")


def echo(body: Example):
    return {"count": body.count}


# Two small routes that exist only while testing.
app.add_api_route("/api/v1/test-crash", crash, methods=["GET"])
app.add_api_route("/api/v1/test-echo", echo, methods=["POST"])


def test_bad_input_gives_400_not_422(client):
    response = client.post("/api/v1/test-echo", json={"count": "not a number"})
    assert response.status_code == 400
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == 400
    assert body["error"]["message"] == "Invalid input"
    assert "count" in body["error"]["details"][0]


def test_broken_json_gives_400(client):
    response = client.post("/api/v1/test-echo", content="{not json", headers={"Content-Type": "application/json"})
    assert response.status_code == 400


def test_unknown_url_gives_404_in_json_format(client):
    response = client.get("/api/v1/does-not-exist")
    assert response.status_code == 404
    assert response.json() == {"success": False, "error": {"code": 404, "message": "Not Found"}}


def test_crash_gives_500_without_details(client):
    response = client.get("/api/v1/test-crash")
    assert response.status_code == 500
    assert response.json() == {"success": False, "error": {"code": 500, "message": "Internal server error"}}
    assert "secret internal detail" not in response.text


def test_success_format(client):
    body = client.get("/api/v1/health").json()
    assert body["success"] is True
    assert "data" in body
    assert "message" in body
