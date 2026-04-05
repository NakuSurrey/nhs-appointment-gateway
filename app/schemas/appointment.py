"""
Pydantic schemas for appointment data — create, update, and response shapes.

The appointment is the central piece of the system.
It links a patient to a clinic at a specific date and time.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class AppointmentCreate(BaseModel):
    """Shape of the data needed to book a new appointment."""
    patient_id: int = Field(
        ...,
        gt=0,
        description="ID of the patient being booked",
        examples=[1],
    )
    clinic_id: int = Field(
        ...,
        gt=0,
        description="ID of the clinic the appointment is at",
        examples=[1],
    )
    appointment_date: datetime = Field(
        ...,
        description="Date and time of the appointment in ISO format",
        examples=["2026-04-10T09:30:00"],
    )
    appointment_type: str = Field(
        default="GP",
        max_length=50,
        description="Type: GP, Specialist, Follow-Up, or Emergency",
        examples=["GP"],
    )
    notes: Optional[str] = Field(
        None,
        description="Optional notes about the appointment",
        examples=["Patient requested morning slot"],
    )


class AppointmentUpdate(BaseModel):
    """
    Shape of the data needed to update an existing appointment.
    All fields optional — only send what needs to change.
    """
    appointment_date: Optional[datetime] = None
    status: Optional[str] = Field(
        None,
        pattern=r"^(scheduled|completed|cancelled|no_show)$",
        description="Must be one of: scheduled, completed, cancelled, no_show",
    )
    appointment_type: Optional[str] = Field(None, max_length=50)
    notes: Optional[str] = None


class AppointmentResponse(BaseModel):
    """Shape of an appointment record returned by the API."""
    id: int
    patient_id: int
    clinic_id: int
    appointment_date: datetime
    status: str
    appointment_type: str
    notes: Optional[str]
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class AppointmentListResponse(BaseModel):
    """Wrapping a list of appointments with pagination metadata."""
    appointments: list[AppointmentResponse]
    total: int
    page: int
    page_size: int
