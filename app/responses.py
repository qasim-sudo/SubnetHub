"""Helpers that build the one JSON format used by every response.

Success: {"success": true,  "data": ..., "message": "..."}
Error:   {"success": false, "error": {"code": 404, "message": "..."}}
"""

from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse


def success(data=None, message="OK", status_code=200):
    # jsonable_encoder turns datetimes and similar values into plain JSON text.
    body = {"success": True, "data": jsonable_encoder(data), "message": message}
    return JSONResponse(status_code=status_code, content=body)


def error(status_code, message, details=None):
    error_part = {"code": status_code, "message": message}
    if details is not None:
        error_part["details"] = details
    body = {"success": False, "error": error_part}
    return JSONResponse(status_code=status_code, content=body)
