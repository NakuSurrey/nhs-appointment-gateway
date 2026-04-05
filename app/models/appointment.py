"""
Defines the Appointments table.
This is the core table — it connects patients to clinics with a date and status.
The dashboard will query this table to show metrics like wait times and no-show rates.
"""

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Appointment(Base):
    __tablename__ = "appointments"

    # primary key — unique appointment ID
    id = Column(Integer, primary_key=True, index=True)

    # foreign key linking to the patients table
    # if the patient is deleted, cascade deletes their appointments too
    patient_id = Column(
        Integer,
        ForeignKey("patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # foreign key linking to the clinics table
    clinic_id = Column(
        Integer,
        ForeignKey("clinics.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # the date and time the appointment is scheduled for
    # indexed because the dashboard filters and sorts by this column constantly
    appointment_date = Column(DateTime(timezone=True), nullable=False, index=True)

    # current status of the appointment
    # allowed values: "scheduled", "completed", "cancelled", "no_show"
    status = Column(String(20), nullable=False, default="scheduled")

    # optional notes added by the doctor or receptionist
    notes = Column(Text, nullable=True)

    # type of appointment — "GP", "Specialist", "Follow-Up", "Emergency"
    appointment_type = Column(String(50), nullable=False, default="GP")

    # when this record was created
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # when this record was last changed
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    # relationships — linking back to patient and clinic objects
    patient = relationship("Patient", back_populates="appointments")
    clinic = relationship("Clinic", back_populates="appointments")

    def __repr__(self) -> str:
        return (
            f"<Appointment(id={self.id}, patient_id={self.patient_id}, "
            f"status='{self.status}')>"
        )
