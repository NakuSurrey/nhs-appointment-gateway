"""
Defines the Patients table.
Each row represents one patient in the system.
Using pseudonymised data — no real NHS numbers, just fake generated data.
This keeps the project GDPR-compliant.
"""

from sqlalchemy import Column, Integer, String, Date, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Patient(Base):
    __tablename__ = "patients"

    # primary key — unique patient ID
    id = Column(Integer, primary_key=True, index=True)

    # pseudonymised NHS number — a 10-digit string, not the real one
    # unique=True means no two patients can have the same number
    nhs_number = Column(String(10), unique=True, nullable=False, index=True)

    # patient's first name — using fake data from the Faker library
    first_name = Column(String(100), nullable=False)

    # patient's last name
    last_name = Column(String(100), nullable=False)

    # date of birth — stored as a date type, not a string
    date_of_birth = Column(Date, nullable=False)

    # contact phone number
    phone = Column(String(20), nullable=True)

    # email address — optional, not every patient has one
    email = Column(String(150), nullable=True)

    # postcode — useful for geographic queries on appointment distribution
    postcode = Column(String(10), nullable=True)

    # when this record was first created — automatically set by the database
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # when this record was last updated — automatically updates on every change
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    # relationship — one patient has many appointments
    appointments = relationship("Appointment", back_populates="patient")

    def __repr__(self) -> str:
        return f"<Patient(id={self.id}, nhs_number='{self.nhs_number}')>"
