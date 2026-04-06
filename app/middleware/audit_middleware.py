"""
Audit middleware — automatically logs EVERY API request to the audit_logs table.

This sits between the client and the route function.
It runs before and after every single request, no exceptions.

The flow:
    Step 1 → client sends a request (e.g. GET /patients)
    Step 2 → this middleware intercepts it BEFORE the route function runs
    Step 3 → it records the start time
    Step 4 → the request passes through to the route function
    Step 5 → the route function returns a response
    Step 6 → this middleware intercepts the response AFTER the route function
    Step 7 → it calculates how long the request took
    Step 8 → it writes a log entry to the audit_logs table
    Step 9 → it checks if this is an out-of-hours request (6pm to 8am)
    Step 10 → if out-of-hours, the severity is set to "warning"
    Step 11 → the response is sent back to the client

This means no route function needs to manually log anything.
The middleware handles it automatically for every endpoint.
"""

import time
from datetime import datetime, timezone

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.database import SessionLocal
from app.models.audit_log import AuditLog


# paths that should NOT be logged — health checks and docs generate noise
EXCLUDED_PATHS = {
    "/",
    "/health",
    "/docs",
    "/redoc",
    "/openapi.json",
    "/docs/oauth2-redirect",
    "/favicon.ico",
}


def _is_out_of_hours(timestamp: datetime) -> bool:
    """
    Checking if a timestamp falls outside normal business hours.
    Business hours: 8:00 AM to 6:00 PM (08:00 to 18:00).
    Anything outside this window is flagged.

    The flow:
        Step 1 → extract the hour from the timestamp
        Step 2 → if the hour is before 8 or after 17 (i.e. 6pm onwards), return True
        Step 3 → otherwise return False
    """
    hour = timestamp.hour
    return hour < 8 or hour >= 18


def _extract_staff_info_from_path(path: str) -> str:
    """
    Building a readable description of what endpoint was accessed.
    Turns "/patients/42" into "patients:42" for the audit log.
    """
    # removing leading slash and splitting
    parts = path.strip("/").split("/")
    if len(parts) >= 2:
        return f"{parts[0]}:{'/'.join(parts[1:])}"
    elif len(parts) == 1 and parts[0]:
        return parts[0]
    return "root"


class AuditMiddleware(BaseHTTPMiddleware):
    """
    Middleware that logs every API request to the audit_logs table.
    Attached to the FastAPI app in main.py.
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        """
        The main middleware function.
        Runs on every single request that hits the API.
        """
        # skipping health checks and docs — they create too much noise
        if request.url.path in EXCLUDED_PATHS:
            return await call_next(request)

        # recording the start time — used to calculate request duration
        start_time = time.time()

        # letting the request pass through to the route function
        response = await call_next(request)

        # calculating how long the request took in milliseconds
        duration_ms = round((time.time() - start_time) * 1000, 2)

        # extracting request details
        method = request.method
        path = request.url.path
        client_ip = request.client.host if request.client else "unknown"
        status_code = response.status_code
        now = datetime.now(timezone.utc)

        # determining severity
        severity = "normal"

        # rule 1: out-of-hours access is a warning
        if _is_out_of_hours(now):
            severity = "warning"

        # rule 2: failed auth attempts are warnings
        if status_code == 401:
            severity = "warning"

        # rule 3: forbidden access attempts are warnings
        if status_code == 403:
            severity = "warning"

        # building the log entry
        # using a separate database session — the request's session may already be closed
        db = SessionLocal()
        try:
            log_entry = AuditLog(
                # staff_id 0 means "unknown/system" — the middleware cannot decode
                # the JWT token easily, so the route-level logging handles user identification
                # this middleware logs the raw request itself
                staff_id=0,
                staff_username="middleware",
                action=f"{method} {path}",
                resource=_extract_staff_info_from_path(path),
                ip_address=client_ip,
                details=(
                    f"Status: {status_code}, "
                    f"Duration: {duration_ms}ms"
                ),
                severity=severity,
                created_at=now,
            )
            db.add(log_entry)
            db.commit()
        except Exception:
            # if logging fails, the request still goes through
            # never block a request because of a logging failure
            db.rollback()
        finally:
            db.close()

        return response
