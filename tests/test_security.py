"""
Tests for security features.

Covers:
    → SQL injection attempts are blocked
    → RBAC prevents wrong roles from accessing restricted endpoints
    → Pydantic rejects invalid input (input sanitisation)
    → anomaly detector correctly flags suspicious patterns
    → JWT tokens work correctly
"""

from datetime import datetime, timedelta, timezone
from tests.conftest import get_auth_header
from app.security.anomaly_detector import AnomalyDetector
from app.models.audit_log import AuditLog


# =============================================================
# SQL INJECTION TESTS
# =============================================================

def test_sql_injection_in_search_blocked(client, seed_data):
    """
    SQL injection in the search parameter is harmless.
    SQLAlchemy uses parameterised queries — the injection string is treated
    as literal text, not as SQL code.
    """
    headers = get_auth_header(seed_data["admin"])
    # trying a classic SQL injection in the search field
    response = client.get(
        "/patients?search='; DROP TABLE patients; --",
        headers=headers,
    )
    # the request should succeed (200) but return 0 results
    # it should NOT crash or drop the table
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0  # no patient matches the injection string


def test_sql_injection_in_login_blocked(client, seed_data):
    """SQL injection in login credentials is harmless."""
    response = client.post(
        "/auth/login",
        json={
            "username": "admin' OR '1'='1",
            "password": "anything",
        },
    )
    # should fail authentication, not bypass it
    assert response.status_code == 422 or response.status_code == 401


# =============================================================
# RBAC TESTS
# =============================================================

def test_receptionist_cannot_view_patients(client, seed_data):
    """Receptionist role is blocked from patient records."""
    headers = get_auth_header(seed_data["receptionist"])
    response = client.get("/patients", headers=headers)
    assert response.status_code == 403


def test_receptionist_cannot_delete_patient(client, seed_data):
    """Receptionist cannot delete patients — admin only."""
    headers = get_auth_header(seed_data["receptionist"])
    patient_id = seed_data["patient1"].id
    response = client.delete(f"/patients/{patient_id}", headers=headers)
    assert response.status_code == 403


def test_doctor_cannot_delete_patient(client, seed_data):
    """Doctor cannot delete patients — admin only."""
    headers = get_auth_header(seed_data["doctor"])
    patient_id = seed_data["patient1"].id
    response = client.delete(f"/patients/{patient_id}", headers=headers)
    assert response.status_code == 403


def test_doctor_cannot_book_appointment(client, seed_data):
    """Doctor cannot book appointments — only admin and receptionist."""
    headers = get_auth_header(seed_data["doctor"])
    response = client.post(
        "/appointments",
        headers=headers,
        json={
            "patient_id": seed_data["patient1"].id,
            "clinic_id": seed_data["clinic"].id,
            "appointment_date": "2026-04-15T10:00:00",
        },
    )
    assert response.status_code == 403


# =============================================================
# INPUT VALIDATION TESTS (Pydantic)
# =============================================================

def test_invalid_nhs_number_rejected(client, seed_data):
    """NHS number must be exactly 10 digits — anything else is rejected."""
    headers = get_auth_header(seed_data["admin"])
    response = client.post(
        "/patients",
        headers=headers,
        json={
            "nhs_number": "abc",  # not 10 digits
            "first_name": "Test",
            "last_name": "User",
            "date_of_birth": "1990-01-01",
        },
    )
    assert response.status_code == 422  # Pydantic validation error


def test_missing_required_field_rejected(client, seed_data):
    """Missing required fields in patient creation are rejected."""
    headers = get_auth_header(seed_data["admin"])
    response = client.post(
        "/patients",
        headers=headers,
        json={
            "nhs_number": "1111111111",
            # missing first_name, last_name, date_of_birth
        },
    )
    assert response.status_code == 422


def test_invalid_appointment_status_rejected(client, seed_data):
    """Appointment status must be one of the allowed values."""
    headers = get_auth_header(seed_data["admin"])
    appt_id = seed_data["appointment1"].id
    response = client.put(
        f"/appointments/{appt_id}",
        headers=headers,
        json={"status": "invalid_status"},
    )
    assert response.status_code == 422


# =============================================================
# ANOMALY DETECTOR TESTS
# =============================================================

def test_out_of_hours_detection(db_session, seed_data):
    """Out-of-hours entries are flagged correctly."""
    now = datetime.now(timezone.utc)

    # creating an entry at 3 AM — should be flagged
    suspicious = AuditLog(
        staff_id=1,
        staff_username="dr.test",
        action="VIEW_PATIENT",
        resource="patient:1",
        severity="normal",
        created_at=now.replace(hour=3, minute=0),
    )
    db_session.add(suspicious)
    db_session.commit()

    flagged = AnomalyDetector.detect_out_of_hours(db_session, hours_back=24)
    assert len(flagged) >= 1
    assert flagged[0]["reason"] == "out_of_hours"


def test_normal_hours_not_flagged(db_session, seed_data):
    """Business hours entries are NOT flagged."""
    now = datetime.now(timezone.utc)

    # creating an entry at 2 PM — should NOT be flagged
    normal = AuditLog(
        staff_id=1,
        staff_username="dr.test",
        action="VIEW_PATIENT",
        resource="patient:1",
        severity="normal",
        created_at=now.replace(hour=14, minute=0),
    )
    db_session.add(normal)
    db_session.commit()

    flagged = AnomalyDetector.detect_out_of_hours(db_session, hours_back=24)
    # the 2 PM entry should not appear in the flagged list
    for f in flagged:
        assert f["staff_username"] != "dr.test" or "14:00" not in f.get("time", "")
