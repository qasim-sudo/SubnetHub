"""System routes: GET /health (is the server and database up?) and GET /whoami (who is connecting?)."""

import socket

from fastapi import APIRouter, Request

from app.config import SERVER_IP
from app.database import check_database, engine
from app.responses import success

router = APIRouter(tags=["system"])


def get_client_ip(request):
    """The client's IP. Our code never reads X-Forwarded-For itself (anyone can fake a header).

    Phase 3: gunicorn runs with --forwarded-allow-ips=192.168.6.10, so when a request comes
    from Nginx on VM1 (and only then), uvicorn puts the browser's IP from X-Forwarded-For here.
    """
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


@router.get("/health")
def health():
    database_ok = check_database(engine)
    data = {
        "hostname": socket.gethostname(),
        # Read from .env on purpose: gethostbyname() would give 127.0.1.1 on some Linux setups.
        "server_ip": SERVER_IP,
        "database": database_ok,
    }
    if database_ok:
        message = "Server is up, database reachable"
    else:
        message = "Server is up, database NOT reachable"
    return success(data, message)


@router.get("/whoami")
def whoami(request: Request):
    client_ip = get_client_ip(request)
    if is_local_ip(client_ip):
        where = "local"
    else:
        where = "remote"
    data = {
        "client_ip": client_ip,
        "server_ip": SERVER_IP,
        "connection": where,
        # Behind Nginx the TCP client is Nginx itself, and Nginx puts the browser's IP
        # in the X-Real-IP header. We only SHOW it: a client that talks to the backend
        # directly could write any value there, so we never decide anything with it.
        "x_real_ip": request.headers.get("x-real-ip"),
    }
    return success(data, "You are connecting from a " + where + " machine")
