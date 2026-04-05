"""
Pydantic schemas for patient data — create, update, and response shapes.

Three separate schemas exist because:
    → PatientCreate: what the client sends when adding a new patient
    → PatientUpdate: what the client sends when editing an existing patient (all fields optional)
    → PatientResponse: what the API sends back (includes id and timestamps)
"""

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field, EmailStr


class PatientCreate(BaseModel):
    """Shape of the data needed to create a new patient."""
    nhs_number: str = Field(
        ...,
        min_length=10,
        max_length=10,
        pattern=r"^\d{10}$",
        description="10-digit pseudonymised NHS number",
        examples=["1234567890"],
    )
    first_name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Patient's first name",
        examples=["John"],
    )
    last_name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Patient's last name",
        examples=["Smith"],
    )
    date_of_birth: date = Field(
        ...,
        description="Patient's date of birth in YYYY-MM-DD format",
        examples=["1990-01-15"],
    )
    phone: Optional[str] = Field(
        None,
        max_length=20,
        description="Contact phone number",
        examples=["07700900000"],
    )
    email: Optional[str] = Field(
        None,
        max_length=150,
        description="Email address",
        examples=["john.smith@email.com"],
    )
    postcode: Optional[str] = Field(
        None,
        max_length=10,
        description="UK postcode",
        examples=["LS1 4AP"],
    )


class PatientUpdate(BaseModel):
    """
    Shape of the data needed to update an existing patient.
    Every field is optional — the client only sends what they want to change.
    """
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    phone: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=150)
    postcode: Optional[str] = Field(None, max_length=10)


class PatientResponse(BaseModel):
    """Shape of a patient record returned by the API."""
    id: int
    nhs_number: str
    first_name: str
    last_name: str
    date_of_birth: date
    phone: Optional[str]
    email: Optional[str]
    postcode: Optional[str]
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class PatientListResponse(BaseModel):
    """
    Wrapping a list of patients with pagination metadata.
    The dashboard uses total and page info to render page controls.
    """
    patients: list[PatientResponse]
    total: int
    page: int
    page_size: int
