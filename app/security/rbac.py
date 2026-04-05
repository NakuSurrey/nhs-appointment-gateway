"""
Role-Based Access Control (RBAC) — controls what each user role can do.

Three roles exist:
    admin        → can do everything: view patients, book appointments, view audit logs
    doctor       → can view patients and appointments for their clinic
    receptionist → can only book and cancel appointments

The flow when a request arrives:
    Step 1 → get_current_user() extracts the JWT token from the request header
    Step 2 → it decodes the token to get the user's ID, username, and role
    Step 3 → it loads the full staff record from the database
    Step 4 → require_role() checks if that role is allowed to access the endpoint
    Step 5 → if allowed, the request continues — if not, a 403 Forbidden error is returned
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.staff import Staff
from app.security.jwt_handler import verify_access_token

# this tells FastAPI where the login endpoint is
# when a client sends a request, FastAPI looks for the token in the "Authorization" header
# the format is: Authorization: Bearer <token>
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> Staff:
    """
    Extracting and verifying the current user from the JWT token.

    The flow:
        Step 1 → FastAPI pulls the token from the Authorization header (via oauth2_scheme)
        Step 2 → verify_access_token decodes it and returns the payload
        Step 3 → if the token is invalid, raise a 401 Unauthorized error
        Step 4 → extract the staff_id from the payload
        Step 5 → load the full Staff record from the database
        Step 6 → if the staff record does not exist or is deactivated, raise 401
        Step 7 → return the Staff object — the route function can now use it

    This function is used as a FastAPI dependency:
        @router.get("/patients")
        def list_patients(current_user: Staff = Depends(get_current_user)):
            ...
    """
    # decoding the token
    payload = verify_access_token(token)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token is invalid or has expired. Please log in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # extracting the staff ID from the token payload
    staff_id: int = payload.get("staff_id")
    if staff_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token payload is missing staff_id. Please log in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # loading the staff record from the database
    staff = db.query(Staff).filter(Staff.id == staff_id).first()

    if staff is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Staff account not found. It may have been deleted.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not staff.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated. Contact an administrator.",
        )

    return staff


def require_role(*allowed_roles: str):
    """
    A dependency factory that checks if the current user's role is in the allowed list.

    Usage in a route:
        @router.get("/audit/logs")
        def get_logs(current_user: Staff = Depends(require_role("admin"))):
            ...

    The flow:
        Step 1 → require_role("admin", "doctor") is called at import time
        Step 2 → it returns the inner function role_checker
        Step 3 → when a request arrives, FastAPI calls role_checker
        Step 4 → role_checker calls get_current_user to get the staff object
        Step 5 → it checks if staff.role is in the allowed_roles tuple
        Step 6 → if not, it raises a 403 Forbidden error
        Step 7 → if yes, it returns the staff object to the route function
    """

    def role_checker(
        current_user: Staff = Depends(get_current_user),
    ) -> Staff:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    f"Access denied. Your role '{current_user.role}' is not allowed. "
                    f"Required: {', '.join(allowed_roles)}."
                ),
            )
        return current_user

    return role_checker
