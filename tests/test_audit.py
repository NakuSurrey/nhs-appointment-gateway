"""
Tests for the audit logging system.

Covers:
    → login attempts are logged
    → patient views are logged
    → audit log endpoint returns entries
    → only admin can access audit logs
    → audit stats endpoint works
"""

from tests.conftest import get_auth_header


def test_failed_login_is_logged(client, seed_data):
    """A failed login attempt creates an audit log entry."""
    # triggering a failed login
    client.post(
        "/auth/login",
        json={"username": "admin", "password": "wrongpassword"},
    )

    # checking the audit log as admin
    headers = get_auth_header(seed_data["admin"])
    response = client.get("/audit/logs?action=FAILED_LOGIN", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1


def test_patient_view_is_logged(client, seed_data):
    """Viewing a patient record creates an audit log entry."""
    headers = get_auth_header(seed_data["admin"])
    patient_id = seed_data["patient1"].id

    # viewing a patient
    client.get(f"/patients/{patient_id}", headers=headers)

    # checking the audit log
    response = client.get("/audit/logs?action=VIEW_PATIENT", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1


def test_audit_logs_admin_only(client, seed_data):
    """Doctor cannot access audit logs — admin only."""
    headers = get_auth_header(seed_data["doctor"])
    response = client.get("/audit/logs", headers=headers)
    assert response.status_code == 403


def test_audit_logs_receptionist_forbidden(client, seed_data):
    """Receptionist cannot access audit logs."""
    headers = get_auth_header(seed_data["receptionist"])
    response = client.get("/audit/logs", headers=headers)
    assert response.status_code == 403


def test_audit_warnings_endpoint(client, seed_data):
    """Warnings endpoint returns a list (possibly empty)."""
    headers = get_auth_header(seed_data["admin"])
    response = client.get("/audit/warnings", headers=headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_audit_stats_endpoint(client, seed_data):
    """Audit stats endpoint returns severity counts."""
    headers = get_auth_header(seed_data["admin"])
    response = client.get("/audit/stats", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert "total_entries" in data
    assert "by_severity" in data


def test_anomaly_scan_endpoint(client, seed_data):
    """Anomaly scan endpoint runs and returns a report."""
    headers = get_auth_header(seed_data["admin"])
    response = client.post("/audit/scan", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert "total_anomalies_found" in data
    assert "scan_time" in data
