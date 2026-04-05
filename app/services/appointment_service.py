"""
Handles all appointment business logic — booking, cancelling, querying.

The routers call these methods. These methods talk to the database.
This separation means the router files stay clean (just HTTP handling)
and all the real work happens here.

The flow for booking an appointment:
    Step 1 → router receives the request and validates it with Pydantic
    Step 2 → router calls AppointmentService.create_appointment()
    Step 3 → this method checks the patient and clinic exist
    Step 4 → creates the appointment row in the database
    Step 5 → returns the created appointment object to the router
    Step 6 → router converts it to a Pydantic response and sends it back
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import desc, func

from app.models.appointment import Appointment
from app.models.patient import Patient
from app.models.clinic import Clinic


class AppointmentService:
    """All appointment operations are grouped here."""

    @staticmethod
    def create_appointment(
        db: Session,
        patient_id: int,
        clinic_id: int,
        appointment_date: datetime,
        appointment_type: str = "GP",
        notes: Optional[str] = None,
    ) -> Appointment:
        """
        Booking a new appointment.

        The flow:
            Step 1 → check the patient exists in the database
            Step 2 → check the clinic exists and is active
            Step 3 → create the appointment row
            Step 4 → commit and return it
        """
        # verifying the patient exists
        patient = db.query(Patient).filter(Patient.id == patient_id).first()
        if patient is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Patient with ID {patient_id} not found.",
            )

        # verifying the clinic exists and is active
        clinic = db.query(Clinic).filter(Clinic.id == clinic_id).first()
        if clinic is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Clinic with ID {clinic_id} not found.",
            )
        if not clinic.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Clinic '{clinic.name}' is not currently accepting appointments.",
            )

        # creating the appointment
        appointment = Appointment(
            patient_id=patient_id,
            clinic_id=clinic_id,
            appointment_date=appointment_date,
            appointment_type=appointment_type,
            notes=notes,
            status="scheduled",
        )

        db.add(appointment)
        db.commit()
        db.refresh(appointment)
        return appointment

    @staticmethod
    def get_appointment(db: Session, appointment_id: int) -> Appointment:
        """Looking up a single appointment by its ID."""
        appointment = (
            db.query(Appointment)
            .filter(Appointment.id == appointment_id)
            .first()
        )
        if appointment is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Appointment with ID {appointment_id} not found.",
            )
        return appointment

    @staticmethod
    def list_appointments(
        db: Session,
        page: int = 1,
        page_size: int = 20,
        clinic_id: Optional[int] = None,
        patient_id: Optional[int] = None,
        status_filter: Optional[str] = None,
    ) -> tuple[list[Appointment], int]:
        """
        Querying appointments with optional filters and pagination.

        The flow:
            Step 1 → start with a base query
            Step 2 → apply any filters
            Step 3 → count total results
            Step 4 → sort by date (newest first) and paginate
            Step 5 → return the list and total count
        """
        query = db.query(Appointment)

        if clinic_id:
            query = query.filter(Appointment.clinic_id == clinic_id)

        if patient_id:
            query = query.filter(Appointment.patient_id == patient_id)

        if status_filter:
            query = query.filter(Appointment.status == status_filter)

        total = query.count()

        appointments = (
            query
            .order_by(desc(Appointment.appointment_date))
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )

        return appointments, total

    @staticmethod
    def update_appointment(
        db: Session,
        appointment_id: int,
        update_data: dict,
    ) -> Appointment:
        """
        Updating an existing appointment.
        Only the fields present in update_data are changed.
        """
        appointment = AppointmentService.get_appointment(db, appointment_id)

        for field, value in update_data.items():
            if value is not None:
                setattr(appointment, field, value)

        db.commit()
        db.refresh(appointment)
        return appointment

    @staticmethod
    def cancel_appointment(db: Session, appointment_id: int) -> Appointment:
        """
        Cancelling an appointment — sets status to 'cancelled'.
        Does not delete it from the database — the record is kept for audit purposes.
        """
        appointment = AppointmentService.get_appointment(db, appointment_id)

        if appointment.status == "cancelled":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This appointment is already cancelled.",
            )

        appointment.status = "cancelled"
        db.commit()
        db.refresh(appointment)
        return appointment

    @staticmethod
    def get_dashboard_stats(db: Session) -> dict:
        """
        Generating summary statistics for the dashboard.
        The dashboard calls this once to populate all the metric cards at the top.
        """
        total = db.query(Appointment).count()
        scheduled = (
            db.query(Appointment)
            .filter(Appointment.status == "scheduled")
            .count()
        )
        completed = (
            db.query(Appointment)
            .filter(Appointment.status == "completed")
            .count()
        )
        cancelled = (
            db.query(Appointment)
            .filter(Appointment.status == "cancelled")
            .count()
        )
        no_show = (
            db.query(Appointment)
            .filter(Appointment.status == "no_show")
            .count()
        )

        # calculating no-show rate as a percentage
        no_show_rate = round((no_show / total * 100), 1) if total > 0 else 0.0

        # counting appointments per clinic
        clinic_counts = (
            db.query(
                Clinic.name,
                func.count(Appointment.id).label("count"),
            )
            .join(Appointment, Appointment.clinic_id == Clinic.id)
            .group_by(Clinic.name)
            .all()
        )

        return {
            "total_appointments": total,
            "scheduled": scheduled,
            "completed": completed,
            "cancelled": cancelled,
            "no_show": no_show,
            "no_show_rate": no_show_rate,
            "appointments_by_clinic": [
                {"clinic": name, "count": count}
                for name, count in clinic_counts
            ],
        }
