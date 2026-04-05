"""
Authentication router — handles login and token generation.

Endpoints:
    POST /auth/login  → takes username + password, returns JWT token

This is the only unprotected endpoint in the system.
Every other endpoint requires a valid JWT token in the header.
"""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.auth import LoginRequest, TokenResponse
from app.services.auth_service import AuthService
from app.services.audit_service import AuditService
from app.security.rate_limiter import limiter

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Log in and receive a JWT token",
    description="Send username and password to receive a bearer token for API access.",
)
@limiter.limit("10/minute")
def login(
    request: Request,
    login_data: LoginRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """
    The full login flow:
        Step 1 → receive username and password from the client
        Step 2 → rate limiter checks if this IP has exceeded 10 attempts per minute
        Step 3 → AuthService.authenticate() checks credentials against the database
        Step 4 → if credentials are wrong, log the failed attempt and return 401
        Step 5 → if correct, log the successful login and return the JWT token
    """
    # attempting to authenticate
    result = AuthService.authenticate(db, login_data.username, login_data.password)

    if result is None:
        # logging the failed login attempt — useful for detecting brute force attacks
        AuditService.log_action(
            db=db,
            staff_id=0,
            staff_username=login_data.username,
            action="FAILED_LOGIN",
            ip_address=request.client.host if request.client else "unknown",
            details=f"Failed login attempt for username: {login_data.username}",
            severity="warning",
        )

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # logging the successful login
    AuditService.log_action(
        db=db,
        staff_id=0,
        staff_username=login_data.username,
        action="LOGIN",
        ip_address=request.client.host if request.client else "unknown",
        details=f"Successful login for username: {login_data.username}",
        severity="normal",
    )

    return TokenResponse(**result)
