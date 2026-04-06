"""
Shared test fixtures — used by all test files.

A fixture is a reusable piece of setup code.
Instead of each test creating its own database and client from scratch,
they import these fixtures and get a clean test environment automatically.

The flow:
    Step 1 → pytest sees a test function that needs "client" or "db_session"
    Step 2 → it calls the matching fixture function here
    Step 3 → the fixture creates an in-memory SQLite database
    Step 4 → it creates all tables, seeds test data, and returns a test client
    Step 5 → the test runs using this clean environment
    Step 6 → after the test, the fixture cleans everything up
"""

import pytest
from datetime import date, datetime, timedelta, timezone
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from app.database import Base, get_db
from app.main import app
from app.models import Patient, Clinic, Staff, Appointment, AuditLog
from app.services.auth_service import AuthService
from app.security.jwt_handler import create_access_token

# importing the middleware module so we can override its SessionLocal
import app.middleware.audit_middleware as audit_middleware_module

# using a file-based SQLite database for testing instead of in-memory
# reason: the audit middleware runs in a different thread, and in-memory SQLite
# databases are not shared between threads. A file-based database is shared.
# check_same_thread=False allows multiple threads to use the same connection.
import os
import tempfile

_test_db_file = os.path.join(tempfile.gettempdir(), "nhs_test.db")
TEST_DATABASE_URL = f"sqlite:///{_test_db_file}"
test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(scope="function")
def db_session():
    """
    Creating a fresh database session for each test.
    Tables are created before the test and dropped after.
    """
    # dropping any leftover tables from a previous test, then creating fresh ones
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        # dropping all tables after the test — clean slate for the next test
        Base.metadata.drop_all(bind=test_engine)


@pytest.fixture(scope="function")
def client(db_session):
    """
    Creating a FastAPI test client that uses the test database.
    Overriding the get_db dependency so the API uses our test database
    instead of the real PostgreSQL database.
    Also overriding the middleware's SessionLocal so it uses the same test database.
    """
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db

    # overriding the middleware's SessionLocal to use the test database
    # without this, the middleware would try to connect to the real PostgreSQL
    original_session_local = audit_middleware_module.SessionLocal
    audit_middleware_module.SessionLocal = TestingSessionLocal

    test_client = TestClient(app)
    yield test_client

    # restoring the original SessionLocal after the test
    audit_middleware_module.SessionLocal = original_session_local
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def seed_data(db_session):
    """
    Seeding the test database with minimal test data.
    Returns a dict containing references to the created objects.
    """
    # creating a test clinic
    clinic = Clinic(name="Test GP Surgery", location="Building A", is_active=True)
    db_session.add(clinic)
    db_session.commit()
    db_session.refresh(clinic)

    # creating test staff — one for each role
    admin = Staff(
        username="admin",
        hashed_password=AuthService.hash_password("admin123"),
        full_name="Test Admin",
        role="admin",
        email="admin@test.co.uk",
        is_active=True,
    )
    doctor = Staff(
        username="dr.test",
        hashed_password=AuthService.hash_password("doctor123"),
        full_name="Dr. Test",
        role="doctor",
        email="doctor@test.co.uk",
        is_active=True,
    )
    receptionist = Staff(
        username="reception",
        hashed_password=AuthService.hash_password("reception123"),
        full_name="Test Receptionist",
        role="receptionist",
        email="reception@test.co.uk",
        is_active=True,
    )
    db_session.add_all([admin, doctor, receptionist])
    db_session.commit()
    for s in [admin, doctor, receptionist]:
        db_session.refresh(s)

    # creating test patients
    patient1 = Patient(
        nhs_number="1234567890",
        first_name="John",
        last_name="Smith",
        date_of_birth=date(1990, 5, 15),
        phone="07700900000",
        email="john@test.co.uk",
        postcode="LS1 4AP",
    )
    patient2 = Patient(
        nhs_number="0987654321",
        first_name="Jane",
        last_name="Doe",
        date_of_birth=date(1985, 3, 22),
    )
    db_session.add_all([patient1, patient2])
    db_session.commit()
    for p in [patient1, patient2]:
        db_session.refresh(p)

    # creating test appointments
    appt1 = Appointment(
        patient_id=patient1.id,
        clinic_id=clinic.id,
        appointment_date=datetime.now(timezone.utc) + timedelta(days=1),
        status="scheduled",
        appointment_type="GP",
    )
    appt2 = Appointment(
        patient_id=patient2.id,
        clinic_id=clinic.id,
        appointment_date=datetime.now(timezone.utc) - timedelta(days=5),
        status="completed",
        appointment_type="Specialist",
    )
    db_session.add_all([appt1, appt2])
    db_session.commit()
    for a in [appt1, appt2]:
        db_session.refresh(a)

    return {
        "clinic": clinic,
        "admin": admin,
        "doctor": doctor,
        "receptionist": receptionist,
        "patient1": patient1,
        "patient2": patient2,
        "appointment1": appt1,
        "appointment2": appt2,
    }


def get_auth_header(staff: Staff) -> dict:
    """
    Helper function — creates a valid JWT token for a staff member
    and returns it as an Authorization header dict.
    """
    token = create_access_token(data={
        "sub": staff.username,
        "staff_id": staff.id,
        "role": staff.role,
    })
    return {"Authorization": f"Bearer {token}"}
