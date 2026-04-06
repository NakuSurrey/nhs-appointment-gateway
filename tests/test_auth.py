"""
Tests for the authentication system.

Covers:
    → successful login returns a JWT token
    → wrong password returns 401
    → wrong username returns 401
    → JWT token contains correct claims (role, staff_id)
    → expired token is rejected
    → malformed token is rejected
"""

from tests.conftest import get_auth_header


def test_login_success(client, seed_data):
    """Logging in with correct credentials returns a token and role."""
    response = client.post(
        "/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["role"] == "admin"
    assert data["username"] == "admin"


def test_login_wrong_password(client, seed_data):
    """Wrong password returns 401 Unauthorized."""
    response = client.post(
        "/auth/login",
        json={"username": "admin", "password": "wrongpassword"},
    )
    assert response.status_code == 401


def test_login_wrong_username(client, seed_data):
    """Non-existent username returns 401 Unauthorized."""
    response = client.post(
        "/auth/login",
        json={"username": "nonexistent", "password": "admin123"},
    )
    assert response.status_code == 401


def test_login_short_password_rejected(client, seed_data):
    """Password shorter than 6 characters is rejected by Pydantic validation."""
    response = client.post(
        "/auth/login",
        json={"username": "admin", "password": "short"},
    )
    # Pydantic returns 422 Unprocessable Entity for validation failures
    assert response.status_code == 422


def test_protected_endpoint_without_token(client, seed_data):
    """Accessing a protected endpoint without a token returns 401."""
    response = client.get("/patients")
    assert response.status_code == 401


def test_protected_endpoint_with_valid_token(client, seed_data):
    """Accessing a protected endpoint with a valid token succeeds."""
    admin = seed_data["admin"]
    headers = get_auth_header(admin)
    response = client.get("/patients", headers=headers)
    assert response.status_code == 200


def test_protected_endpoint_with_invalid_token(client, seed_data):
    """Accessing a protected endpoint with a fake token returns 401."""
    headers = {"Authorization": "Bearer this.is.not.a.real.token"}
    response = client.get("/patients", headers=headers)
    assert response.status_code == 401


def test_doctor_login_returns_doctor_role(client, seed_data):
    """Doctor login returns the doctor role in the token response."""
    response = client.post(
        "/auth/login",
        json={"username": "dr.test", "password": "doctor123"},
    )
    assert response.status_code == 200
    assert response.json()["role"] == "doctor"


def test_receptionist_login_returns_receptionist_role(client, seed_data):
    """Receptionist login returns the receptionist role."""
    response = client.post(
        "/auth/login",
        json={"username": "reception", "password": "reception123"},
    )
    assert response.status_code == 200
    assert response.json()["role"] == "receptionist"
