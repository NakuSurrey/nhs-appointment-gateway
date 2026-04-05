"""
Defines the Clinics table.
Each clinic is a department inside the hospital — like "Cardiology" or "GP Surgery".
Patients get booked into a specific clinic for their appointment.
"""

from sqlalchemy import Column, Integer, String, Boolean
from sqlalchemy.orm import relationship
from app.database import Base


class Clinic(Base):
    # telling SQLAlchemy the actual table name in PostgreSQL
    __tablename__ = "clinics"

    # primary key — unique ID for each clinic, auto-incremented by the database
    id = Column(Integer, primary_key=True, index=True)

    # clinic name — must exist (nullable=False) and must be unique across all clinics
    name = Column(String(100), nullable=False, unique=True)

    # physical location or building of the clinic
    location = Column(String(200), nullable=False)

    # whether the clinic is currently open and accepting appointments
    is_active = Column(Boolean, default=True, nullable=False)

    # relationship — one clinic has many appointments
    # back_populates links this to the "clinic" field on the Appointment model
    appointments = relationship("Appointment", back_populates="clinic")

    def __repr__(self) -> str:
        # helpful string when printing a Clinic object during debugging
        return f"<Clinic(id={self.id}, name='{self.name}')>"
