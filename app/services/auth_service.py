"""
Handles all authentication logic — password hashing, password checking, and token issuing.

The flow when a user logs in:
    Step 1 → client sends username + password
    Step 2 → AuthService.authenticate() looks up the username in the database
    Step 3 → if the username does not exist, return None (login failed)
    Step 4 → if it exists, compare the password against the stored hash
    Step 5 → if the password is wrong, return None (login failed)
    Step 6 → if correct, create a JWT token and return it
"""

from typing import Optional

from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.models.staff import Staff
from app.security.jwt_handler import create_access_token

# bcrypt is the hashing algorithm — it adds a random "salt" to each password
# so even two users with the same password get different hashes
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthService:
    """All authentication operations are grouped here."""

    @staticmethod
    def hash_password(plain_password: str) -> str:
        """
        Taking a plain text password and returning a bcrypt hash.
        The hash is what gets stored in the database — never the plain text.
        """
        return pwd_context.hash(plain_password)

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """
        Checking if a plain text password matches a stored hash.
        bcrypt handles the salt extraction and comparison internally.
        Returns True if they match, False if they do not.
        """
        return pwd_context.verify(plain_password, hashed_password)

    @staticmethod
    def authenticate(
        db: Session,
        username: str,
        password: str,
    ) -> Optional[dict]:
        """
        Full login flow — from username/password to JWT token.

        The flow:
            Step 1 → query the staff table for the given username
            Step 2 → if no match, return None
            Step 3 → if account is deactivated, return None
            Step 4 → verify the password against the stored hash
            Step 5 → if wrong, return None
            Step 6 → if correct, build a token payload and create the JWT
            Step 7 → return the token and user info

        Returns:
            A dict with access_token, token_type, role, and username — or None if login failed.
        """
        # looking up the user by username
        staff = db.query(Staff).filter(Staff.username == username).first()

        if staff is None:
            # username not found — returning None, not an error message
            # this prevents attackers from knowing which usernames exist
            return None

        if not staff.is_active:
            # account has been deactivated by an admin
            return None

        if not AuthService.verify_password(password, staff.hashed_password):
            # password is wrong
            return None

        # building the JWT payload — this data is encoded inside the token
        token_data = {
            "sub": staff.username,       # "sub" is the standard JWT subject claim
            "staff_id": staff.id,
            "role": staff.role,
        }

        # creating the signed token
        access_token = create_access_token(data=token_data)

        return {
            "access_token": access_token,
            "token_type": "bearer",
            "role": staff.role,
            "username": staff.username,
        }
