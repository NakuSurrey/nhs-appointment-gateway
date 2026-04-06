"""
Tests for the appointment CRUD endpoints.

Covers:
    → listing appointments (with and without filters)
    → getting a single appointment by ID
    → booking a new appointment
    → cancelling an appointment
    → getting dashboard statistics
    → role-based access control on appointment endpoints
"""

from tests.conftest import get_auth_header


def test_list_appointments_as_admin(client, seed_data):
    """Admin can list all appointments."""
    headers = get_auth_header(seed_data["admin"])
    response = client.get("/appointments", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert "appointments" in data
    assert "total" in data
    assert data["total"] == 2  # two appointments created in seed_data


def test_list_appointments_as_receptionist(client, seed_data):
    """Receptionist can also list appointments."""
    headers = get_auth_header(seed_data["receptionist"])
    response = client.get("/appointments", headers=headers)
    assert response.status_code == 200


def test_list_appointments_filter_by_status(client, seed_data):
    """Filtering appointments by status returns only matching records."""
    headers = get_auth_header(seed_data["admin"])
    response = client.get("/appointments?status_filter=scheduled", headers=headers)
    assert response.status_code == 200
    data = response.json()
    for appt in data["appointments"]:
        assert appt["status"] == "scheduled"


def test_get_single_appointment(client, seed_data):
    """Getting a single appointment by ID."""
    headers = get_auth_header(seed_data["admin"])
    appt_id = seed_data["appointment1"].id
    response = client.get(f"/appointments/{appt_id}", headers=headers)
    assert response.status_code == 200
    assert response.json()["id"] == appt_id


def test_get_nonexistent_appointment(client, seed_data):
    """Getting a non-existent appointment returns 404."""
    headers = get_auth_header(seed_data["admin"])
    response = client.get("/appointments/99999", headers=headers)
    assert response.status_code == 404


def test_book_appointment_as_receptionist(client, seed_data):
    """Receptionist can book a new appointment."""
    headers = get_auth_header(seed_data["receptionist"])
    response = client.post(
        "/appointments",
        headers=headers,
        json={
            "patient_id": seed_data["patient1"].id,
            "clinic_id": seed_data["clinic"].id,
            "appointment_date": "2026-04-15T10:00:00",
            "appointment_type": "GP",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "scheduled"
    assert data["appointment_type"] == "GP"


def test_book_appointment_doctor_forbidden(client, seed_data):
    """Doctor cannot book appointments — only admin and receptionist can."""
    headers = get_auth_header(seed_data["doctor"])
    response = client.post(
        "/appointments",
        headers=headers,
        json={
            "patient_id": seed_data["patient1"].id,
            "clinic_id": seed_data["clinic"].id,
            "appointment_date": "2026-04-15T10:00:00",
            "appointment_type": "GP",
        },
    )
    assert response.status_code == 403


def test_cancel_appointment(client, seed_data):
    """Cancelling an appointment changes status to 'cancelled'."""
    headers = get_auth_header(seed_data["admin"])
    appt_id = seed_data["appointment1"].id
    response = client.patch(f"/appointments/{appt_id}/cancel", headers=headers)
    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"


def test_cancel_already_cancelled(client, seed_data):
    """Cancelling an already cancelled appointment returns 400."""
    headers = get_auth_header(seed_data["admin"])
    appt_id = seed_data["appointment1"].id
    # cancelling the first time
    client.patch(f"/appointments/{appt_id}/cancel", headers=headers)
    # trying to cancel again
    response = client.patch(f"/appointments/{appt_id}/cancel", headers=headers)
    assert response.status_code == 400


def test_dashboard_stats(client, seed_data):
    """Dashboard stats endpoint returns correct totals."""
    headers = get_auth_header(seed_data["admin"])
    response = client.get("/appointments/stats", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total_appointments"] == 2
    assert "no_show_rate" in data
    assert "appointments_by_clinic" in data
