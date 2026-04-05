# exporting all schemas from one place for clean imports
from app.schemas.auth import LoginRequest, TokenResponse, StaffResponse
from app.schemas.patient import (
    PatientCreate,
    PatientUpdate,
    PatientResponse,
    PatientListResponse,
)
from app.schemas.appointment import (
    AppointmentCreate,
    AppointmentUpdate,
    AppointmentResponse,
    AppointmentListResponse,
)
from app.schemas.audit import AuditLogResponse, AuditLogListResponse

__all__ = [
    "LoginRequest",
    "TokenResponse",
    "StaffResponse",
    "PatientCreate",
    "PatientUpdate",
    "PatientResponse",
    "PatientListResponse",
    "AppointmentCreate",
    "AppointmentUpdate",
    "AppointmentResponse",
    "AppointmentListResponse",
    "AuditLogResponse",
    "AuditLogListResponse",
]
