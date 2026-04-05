"""
Exporting all database models from one place.
Any file that needs a model can do: from app.models import Patient, Appointment, etc.
This keeps imports clean across the whole project.
"""

from app.models.patient import Patient
from app.models.clinic import Clinic
from app.models.staff import Staff
from app.models.appointment import Appointment
from app.models.audit_log import AuditLog

# listing everything that gets exported when someone does "from app.models import *"
__all__ = [
    "Patient",
    "Clinic",
    "Staff",
    "Appointment",
    "AuditLog",
]
