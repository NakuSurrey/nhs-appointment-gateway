"""
Generates fake NHS patient and appointment data using the Faker library.
Run this once after creating the database to fill it with realistic test data.

Usage: python -m scripts.seed_data

The flow:
    Step 1 → connect to the database using our existing config
    Step 2 → clear any existing data (makes this safe to run multiple times)
    Step 3 → create 6 clinics (GP Surgery, Cardiology, etc.)
    Step 4 → create 3 staff members (admin, doctor, receptionist)
    Step 5 → create 200 fake patients with pseudonymised NHS numbers
    Step 6 → create 500 fake appointments spread across the last 90 days
    Step 7 → create some audit log entries including suspicious out-of-hours ones
"""

import random
import sys
import os
from datetime import datetime, timedelta

# adding the project root to the Python path so imports work
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from faker import Faker
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from app.database import engine, SessionLocal, Base
from app.models import Patient, Clinic, Staff, Appointment, AuditLog

# initialising the fake data generator with UK locale for realistic NHS-style data
fake = Faker("en_GB")

# password hashing — same setup used in the auth service later
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def clear_all_data(db: Session) -> None:
    """
    Wiping all existing data before re-seeding.
    Deleting in the correct order — child tables first, parent tables last.
    If we delete parents first, foreign key constraints would block us.

    The order:
        audit_logs      → no children, safe to delete first
        appointments    → depends on patients and clinics
        patients        → depends on nothing except appointments reference it
        staff           → depends on nothing except audit_logs reference it
        clinics         → depends on nothing except appointments reference it
    """
    db.query(AuditLog).delete()
    db.query(Appointment).delete()
    db.query(Patient).delete()
    db.query(Staff).delete()
    db.query(Clinic).delete()
    db.commit()
    print("  [+] Cleared all existing data")


def seed_clinics(db: Session) -> list[Clinic]:
    """Creating 6 NHS-style clinics."""
    clinic_data = [
        {"name": "GP Surgery", "location": "Building A, Ground Floor"},
        {"name": "Cardiology", "location": "Building B, Floor 2"},
        {"name": "Orthopaedics", "location": "Building C, Floor 1"},
        {"name": "Paediatrics", "location": "Building A, Floor 3"},
        {"name": "Dermatology", "location": "Building D, Floor 1"},
        {"name": "Emergency Department", "location": "Building A, Ground Floor"},
    ]

    clinics = []
    for data in clinic_data:
        clinic = Clinic(name=data["name"], location=data["location"], is_active=True)
        db.add(clinic)
        clinics.append(clinic)

    db.commit()
    # refreshing so the IDs are populated after commit
    for clinic in clinics:
        db.refresh(clinic)
    print(f"  [+] Created {len(clinics)} clinics")
    return clinics


def seed_staff(db: Session) -> list[Staff]:
    """
    Creating 3 staff members — one for each role.
    All passwords are hashed. Plain text passwords are never stored.
    """
    staff_data = [
        {
            "username": "admin",
            "full_name": "Sarah Mitchell",
            "role": "admin",
            "email": "sarah.mitchell@nhs-demo.co.uk",
            "password": "admin123",
        },
        {
            "username": "dr.jones",
            "full_name": "Dr. David Jones",
            "role": "doctor",
            "email": "david.jones@nhs-demo.co.uk",
            "password": "doctor123",
        },
        {
            "username": "receptionist1",
            "full_name": "Emma Thompson",
            "role": "receptionist",
            "email": "emma.thompson@nhs-demo.co.uk",
            "password": "reception123",
        },
    ]

    staff_list = []
    for data in staff_data:
        staff = Staff(
            username=data["username"],
            full_name=data["full_name"],
            role=data["role"],
            email=data["email"],
            # hashing the password before storing — never saving plain text
            hashed_password=pwd_context.hash(data["password"]),
            is_active=True,
        )
        db.add(staff)
        staff_list.append(staff)

    db.commit()
    for s in staff_list:
        db.refresh(s)
    print(f"  [+] Created {len(staff_list)} staff members")
    return staff_list


def seed_patients(db: Session, count: int = 200) -> list[Patient]:
    """
    Generating fake patients with pseudonymised NHS numbers.
    NHS numbers are 10 digits — generating random ones that look real but are not.
    """
    patients = []
    used_nhs_numbers: set[str] = set()

    for _ in range(count):
        # generating a unique 10-digit NHS number
        while True:
            nhs_num = str(random.randint(1000000000, 9999999999))
            if nhs_num not in used_nhs_numbers:
                used_nhs_numbers.add(nhs_num)
                break

        patient = Patient(
            nhs_number=nhs_num,
            first_name=fake.first_name(),
            last_name=fake.last_name(),
            date_of_birth=fake.date_of_birth(minimum_age=1, maximum_age=95),
            phone=fake.phone_number()[:20],
            email=fake.email(),
            postcode=fake.postcode(),
        )
        db.add(patient)
        patients.append(patient)

    db.commit()
    for p in patients:
        db.refresh(p)
    print(f"  [+] Created {len(patients)} patients")
    return patients


def seed_appointments(
    db: Session,
    patients: list[Patient],
    clinics: list[Clinic],
    count: int = 500,
) -> list[Appointment]:
    """
    Creating fake appointments spread across the last 90 days.
    Randomly assigning statuses to simulate real appointment patterns.
    """
    statuses = ["scheduled", "completed", "cancelled", "no_show"]
    # weighting so most appointments are completed — realistic distribution
    status_weights = [0.2, 0.5, 0.15, 0.15]

    appointment_types = ["GP", "Specialist", "Follow-Up", "Emergency"]
    type_weights = [0.4, 0.25, 0.25, 0.1]

    appointments = []
    now = datetime.now()

    for _ in range(count):
        # picking a random date in the last 90 days
        days_ago = random.randint(0, 90)
        hour = random.randint(8, 17)  # appointments between 8am and 5pm
        minute = random.choice([0, 15, 30, 45])  # 15-minute slots
        appt_date = now - timedelta(days=days_ago)
        appt_date = appt_date.replace(hour=hour, minute=minute, second=0)

        appointment = Appointment(
            patient_id=random.choice(patients).id,
            clinic_id=random.choice(clinics).id,
            appointment_date=appt_date,
            status=random.choices(statuses, weights=status_weights, k=1)[0],
            appointment_type=random.choices(
                appointment_types, weights=type_weights, k=1
            )[0],
            notes=fake.sentence() if random.random() > 0.6 else None,
        )
        db.add(appointment)
        appointments.append(appointment)

    db.commit()
    print(f"  [+] Created {len(appointments)} appointments")
    return appointments


def seed_audit_logs(db: Session, staff_list: list[Staff]) -> None:
    """
    Creating sample audit log entries.
    Including some suspicious out-of-hours entries that the anomaly detector
    should flag in Phase 3.
    """
    actions = ["VIEW_PATIENT", "BOOK_APPOINTMENT", "CANCEL_APPOINTMENT", "LOGIN"]
    now = datetime.now()

    normal_logs = []
    # creating 50 normal audit entries during business hours
    for _ in range(50):
        staff = random.choice(staff_list)
        days_ago = random.randint(0, 30)
        hour = random.randint(8, 17)
        log_time = now - timedelta(days=days_ago)
        log_time = log_time.replace(hour=hour, minute=random.randint(0, 59))

        log = AuditLog(
            staff_id=staff.id,
            staff_username=staff.username,
            action=random.choice(actions),
            resource=f"patient:{random.randint(1, 200)}",
            ip_address=fake.ipv4(),
            details=f"Normal business hours access",
            severity="normal",
            created_at=log_time,
        )
        db.add(log)
        normal_logs.append(log)

    # creating 5 suspicious out-of-hours entries — these should trigger alerts
    for i in range(5):
        staff = random.choice(staff_list)
        days_ago = random.randint(1, 15)
        # out of hours — between midnight and 5am
        hour = random.randint(0, 4)
        log_time = now - timedelta(days=days_ago)
        log_time = log_time.replace(hour=hour, minute=random.randint(0, 59))

        log = AuditLog(
            staff_id=staff.id,
            staff_username=staff.username,
            action="VIEW_PATIENT",
            resource=f"patient:{random.randint(1, 200)}",
            ip_address=fake.ipv4(),
            details=f"OUT OF HOURS ACCESS — flagged automatically",
            severity="warning",
            created_at=log_time,
        )
        db.add(log)

    db.commit()
    print(f"  [+] Created {len(normal_logs) + 5} audit log entries (5 suspicious)")


def run_seed():
    """
    Main function — runs all seed functions in order.
    Creates all tables first, then fills them with data.
    """
    print("\n=== NHS Appointment Gateway — Seeding Database ===\n")

    # creating all tables defined in our models
    print("[1/7] Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("  [+] Tables created successfully")

    # opening a database session
    db = SessionLocal()

    try:
        # wiping old data first — makes this script safe to run multiple times
        print("[2/7] Clearing existing data (if any)...")
        clear_all_data(db)

        print("[3/7] Seeding clinics...")
        clinics = seed_clinics(db)

        print("[4/7] Seeding staff members...")
        staff_list = seed_staff(db)

        print("[5/7] Seeding patients...")
        patients = seed_patients(db, count=200)

        print("[6/7] Seeding appointments...")
        seed_appointments(db, patients, clinics, count=500)

        print("[7/7] Seeding audit logs...")
        seed_audit_logs(db, staff_list)

        print("\n=== Seeding Complete ===")
        print("  Clinics:      6")
        print("  Staff:        3")
        print("  Patients:     200")
        print("  Appointments: 500")
        print("  Audit Logs:   55 (5 suspicious)")
        print()

    except Exception as e:
        print(f"\n[ERROR] Seeding failed: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()
