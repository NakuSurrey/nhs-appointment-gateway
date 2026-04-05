"""
Handles creating and decoding JWT (JSON Web Token) tokens.

The flow when a user logs in:
    Step 1 → user sends username + password to /auth/login
    Step 2 → auth_service checks the password is correct
    Step 3 → this file creates a JWT token containing the user's ID, username, and role
    Step 4 → the token is sent back to the user
    Step 5 → on every future request, the user sends this token in the header
    Step 6 → this file decodes the token to verify who they are

The token has an expiry time. After it expires, the user must log in again.
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

from jose import JWTError, jwt
from app.config import get_settings

settings = get_settings()

# the algorithm used to sign the token — HS256 is the standard for symmetric signing
ALGORITHM = "HS256"


def create_access_token(
    data: dict,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """
    Creating a new JWT token.

    The flow:
        Step 1 → copy the data dict (so we don't modify the original)
        Step 2 → calculate the expiry time
        Step 3 → add the expiry time to the token payload
        Step 4 → sign the payload with the secret key using HS256
        Step 5 → return the encoded token string

    Parameters:
        data: a dict with keys like "sub" (subject/username), "role", "staff_id"
        expires_delta: how long the token stays valid — defaults to the value in .env
    """
    to_encode = data.copy()

    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=settings.access_token_expire_minutes
        )

    # "exp" is a standard JWT claim — token libraries check this automatically
    to_encode.update({"exp": expire})

    # signing the token — only someone with the secret_key can create or verify this
    encoded_jwt = jwt.encode(
        to_encode,
        settings.secret_key,
        algorithm=ALGORITHM,
    )

    return encoded_jwt


def verify_access_token(token: str) -> Optional[dict]:
    """
    Decoding and verifying a JWT token.

    The flow:
        Step 1 → take the token string from the request header
        Step 2 → decode it using the same secret key and algorithm
        Step 3 → if the token is valid and not expired, return the payload dict
        Step 4 → if anything is wrong (tampered, expired, malformed), return None

    Returns:
        The decoded payload dict if valid, or None if invalid.
    """
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[ALGORITHM],
        )
        return payload
    except JWTError:
        # token is invalid, expired, or tampered with — rejecting it
        return None
