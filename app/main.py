"""
FastAPI application entry point — this is where everything connects.

The flow when the server starts:
    Step 1 → FastAPI creates the application object
    Step 2 → CORS middleware is added (allows the dashboard to talk to the API)
    Step 3 → rate limiter is attached to the app
    Step 4 → all 4 routers are registered (auth, patients, appointments, audit)
    Step 5 → uvicorn starts listening for requests on the configured port

The flow when a request arrives:
    Step 1 → CORS middleware checks if the request origin is allowed
    Step 2 → rate limiter checks if the client has exceeded their limit
    Step 3 → FastAPI matches the URL to a router
    Step 4 → the router's dependency (get_current_user) extracts and verifies the JWT
    Step 5 → RBAC checks if the user's role is allowed
    Step 6 → the route function runs the business logic
    Step 7 → the response is sent back to the client
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.config import get_settings
from app.logging_config import logger
from app.security.rate_limiter import limiter
from app.middleware.audit_middleware import AuditMiddleware
from app.routers import (
    auth_router,
    patients_router,
    appointments_router,
    audit_router,
)

settings = get_settings()

# creating the FastAPI application
app = FastAPI(
    title="NHS Appointment Gateway",
    description=(
        "A secure NHS-style appointment management system with JWT authentication, "
        "Role-Based Access Control (RBAC), audit logging, and anomaly detection. "
        "Built to demonstrate SQL database administration, cyber security principles, "
        "and API design."
    ),
    version="1.0.0",
    docs_url="/docs",       # Swagger UI lives here
    redoc_url="/redoc",     # alternative API docs page
)

# --- CORS middleware ---
# allowing the Streamlit dashboard (running on a different port) to call this API
# in production, restrict origins to only the dashboard URL
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # allowing all origins in development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- audit middleware ---
# logging every single API request automatically — no route needs to do this manually
# must be added BEFORE the rate limiter so it captures rate-limited requests too
app.add_middleware(AuditMiddleware)

# --- rate limiter ---
# attaching the rate limiter to the app so it can track requests
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# --- registering all routers ---
# each router handles one group of endpoints
app.include_router(auth_router)          # /auth/login
app.include_router(patients_router)       # /patients
app.include_router(appointments_router)   # /appointments
app.include_router(audit_router)          # /audit


# logging that the server has started
logger.info(
    "NHS Appointment Gateway started",
    extra={
        "environment": settings.app_env,
        "version": "1.0.0",
    },
)


@app.get(
    "/",
    tags=["Health"],
    summary="Health check endpoint",
)
def health_check():
    """
    A simple health check — returns OK if the server is running.
    Useful for monitoring tools and Docker health checks.
    """
    return {
        "status": "healthy",
        "service": "NHS Appointment Gateway",
        "version": "1.0.0",
        "environment": settings.app_env,
    }


@app.get(
    "/health",
    tags=["Health"],
    summary="Detailed health check",
)
def detailed_health():
    """
    A more detailed health check that confirms the API is fully operational.
    The dashboard calls this before loading data.
    """
    return {
        "status": "healthy",
        "service": "NHS Appointment Gateway",
        "version": "1.0.0",
        "environment": settings.app_env,
        "endpoints": {
            "auth": "/auth/login",
            "patients": "/patients",
            "appointments": "/appointments",
            "audit_logs": "/audit/logs",
            "docs": "/docs",
        },
    }
