"""Creates the FastAPI app: error handlers, request logging and all routers.

Start it from the repo root:  uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
"""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.responses import error
from app.routers import system
from app.routers import auth
from app.routers import labs
from app.routers import subnets
from app.routers import devices
from app.routers import ip_requests
from app.routers import allocations

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("subnethub")

app = FastAPI(
    title="SubnetHub API",
    description="University subnet management (Phase 1)",
    version="1.0.0",
)


@app.middleware("http")
async def log_every_request(request: Request, call_next):
    """Write one log line per request: method, path, status code and client IP."""
    # FastAPI requires middleware to be "async"; our routes are normal functions.
    response = await call_next(request)
    client_ip = "unknown"
    if request.client is not None:
        client_ip = request.client.host
    # Behind Nginx, the real browser IP is in the X-Real-IP header (Nginx adds it).
    real_ip = request.headers.get("x-real-ip")
    if real_ip is None:
        logger.info("%s %s -> %s (client %s)", request.method, request.url.path,
                    response.status_code, client_ip)
    else:
        logger.info("%s %s -> %s (client %s, X-Real-IP %s)", request.method, request.url.path,
                    response.status_code, client_ip, real_ip)
    return response


@app.exception_handler(StarletteHTTPException)
def handle_http_error(request: Request, exc: StarletteHTTPException):
    """Our own errors (raise HTTPException) and unknown URLs (404) in the one JSON format."""
    return error(exc.status_code, str(exc.detail))


@app.exception_handler(RequestValidationError)
def handle_validation_error(request: Request, exc: RequestValidationError):
    """FastAPI gives 422 for bad input by default. The project wants 400, with readable messages."""
    problems = []
    for item in exc.errors():
        # item["loc"] looks like ("body", "email"). We skip the word "body".
        field_names = []
        for part in item["loc"]:
            if part != "body":
                field_names.append(str(part))
        field = ".".join(field_names)
        problems.append(field + ": " + item["msg"])
    return error(400, "Invalid input", problems)


@app.exception_handler(Exception)
def handle_unexpected_error(request: Request, exc: Exception):
    """Any crash: log the details for us, but send only a generic message to the client."""
    logger.exception("Unexpected error on %s %s", request.method, request.url.path)
    return error(500, "Internal server error")


# Every route lives under /api/v1 so a future v2 can live next to it.
API_PREFIX = "/api/v1"
app.include_router(system.router, prefix=API_PREFIX)
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(labs.router, prefix=API_PREFIX)
app.include_router(subnets.router, prefix=API_PREFIX)
app.include_router(devices.router, prefix=API_PREFIX)
app.include_router(ip_requests.router, prefix=API_PREFIX)
app.include_router(allocations.router, prefix=API_PREFIX)
