"""
Pydantic schemas for authentication — login requests and token responses.

Pydantic validates every field automatically.
If a client sends bad data (wrong type, missing field), FastAPI returns a clear
error message before the request even reaches the database.
"""

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    """
    The shape of the data a client must send to log in.
    FastAPI reads the request body and checks it matches this shape.
    """
    # username must be between 3 and 50 characters
    username: str = Field(
        ...,
        min_length=3,
        max_length=50,
        description="The staff member's login username",
        examples=["admin"],
    )
    # password must be at least 6 characters
    password: str = Field(
        ...,
        min_length=6,
        max_length=128,
        description="The staff member's password",
        examples=["admin123"],
    )


class TokenResponse(BaseModel):
    """
    The shape of the response sent back after a successful login.
    Contains the JWT token and its type.
    """
    access_token: str = Field(
        ...,
        description="The JWT token to include in future request headers",
    )
    token_type: str = Field(
        default="bearer",
        description="The type of token — always 'bearer' for JWT",
    )
    role: str = Field(
        ...,
        description="The role of the logged-in user (admin, doctor, receptionist)",
    )
    username: str = Field(
        ...,
        description="The username of the logged-in user",
    )


class StaffResponse(BaseModel):
    """
    The shape of a staff member record returned by the API.
    The hashed_password field is deliberately excluded — never expose password hashes.
    """
    id: int
    username: str
    full_name: str
    role: str
    email: str
    is_active: bool

    class Config:
        # telling Pydantic to read data from SQLAlchemy model objects, not just dicts
        from_attributes = True
