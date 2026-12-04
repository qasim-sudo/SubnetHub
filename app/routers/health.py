"""GET /api/v1/health: is the server up, and can it reach the database?"""

import socket

from fastapi import APIRouter

from app.config import SERVER_IP
from app.database import check_database, engine
from app.responses import success

router = APIRouter(tags=["system"])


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
