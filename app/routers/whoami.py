"""GET /api/v1/whoami: shows the client IP the server sees, and local or remote."""

from fastapi import APIRouter, Request

from app.config import SERVER_IP
from app.responses import success

router = APIRouter(tags=["system"])


def get_client_ip(request):
    """The IP of the TCP connection. We never read X-Forwarded-For (anyone can fake a header)."""
    if request.client is None:
        return "unknown"
    return request.client.host


def is_local_ip(client_ip):
    """Local means the request came from this same laptop."""
    if client_ip == "127.0.0.1" or client_ip == "::1":
        return True
    if client_ip == SERVER_IP:
        return True
    return False


@router.get("/whoami")
def whoami(request: Request):
    client_ip = get_client_ip(request)
    if is_local_ip(client_ip):
        where = "local"
    else:
        where = "remote"
    data = {"client_ip": client_ip, "server_ip": SERVER_IP, "connection": where}
    return success(data, "You are connecting from a " + where + " machine")
