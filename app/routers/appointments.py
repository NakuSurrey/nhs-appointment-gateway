"""
Appointment router — CRUD endpoints for booking and managing appointments.

Endpoints:
    GET    /appointments          → list appointments (paginated, filterable)
    GET    /appointments/stats    → dashboard summary statistics
    GET    /appointments/{id}     → get a single appointment
    POST   /appointments          → book a new appointment
    PUT    /appointments/{id}     → update an appointment
    PATCH  /appointments/{id}/cancel → cancel an appointment

Access control:
    → admin can do everything
    → doctor can view and update appointments
    → receptionist can book and cancel appointments
"""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.staff import Staff
from app.schemas.appointment import (
    AppointmentCreate,
    AppointmentUpdate,
    AppointmentResponse,
    AppointmentListResponse,
)
from app.services.appointment_service import AppointmentService
from app.services.audit_service import AuditService
from app.security.rbac import require_role, get_current_user
from app.security.rate_limiter import limiter

router = APIRouter(
    prefix="/appointments",
    tags=["Appointments"],
)


@router.get(
    "",
    response_model=AppointmentListResponse,
    summary="List appointments with filters and pagination",
)
@limiter.limit("30/minute")
def list_appointments(
    request: Request,
    page: int = 1,
    page_size: int = 20,
    clinic_id: int = None,
    patient_id: int = None,
    status_filter: str = None,
    db: Session = Depends(get_db),
    current_user: Staff = Depends(require_role("admin", "doctor", "receptionist")),
) -> AppointmentListResponse:
    """
    Returning a filtered, paginated list of appointments.
    All three roles can access this — but the data they see may differ in Phase 3.
    """
    appointments, total = AppointmentService.list_appointments(
        db=db,
        page=page,
        page_size=page_size,
        clinic_id=clinic_id,
        patient_id=patient_id,
        status_filter=status_filter,
    )

    # logging this access
    AuditService.log_action(
        db=db,
        staff_id=current_user.id,
        staff_username=current_user.username,
        action="VIEW_APPOINTMENT_LIST",
        ip_address=request.client.host if request.client else "unknown",
        details=f"Listed appointments — page {page}, filters: clinic={clinic_id}, patient={patient_id}, status={status_filter}",
    )

    return AppointmentListResponse(
        appointments=appointments,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/stats",
    summary="Get dashboard summary statistics",
)
@limiter.limit("30/minute")
def get_stats(
    request: Request,
    db: Session = Depends(get_db),
    current_user: Staff = Depends(require_role("admin", "doctor")),
) -> dict:
    """
    Returning summary statistics for the dashboard.
    Only admin and doctor can see overall stats.
    """
    stats = AppointmentService.get_dashboard_stats(db)

    AuditService.log_action(
        db=db,
        staff_id=current_user.id,
        staff_username=current_user.username,
        action="VIEW_STATS",
        ip_address=request.client.host if request.client else "unknown",
        details="Viewed dashboard statistics",
    )

    return stats


@router.get(
    "/{appointment_id}",
    response_model=AppointmentResponse,
    summary="Get a single appointment by ID",
)
@limiter.limit("30/minute")
def get_appointment(
    request: Request,
    appointment_id: int,
    db: Session = Depends(get_db),
    current_user: Staff = Depends(require_role("admin", "doctor", "receptionist")),
) -> AppointmentResponse:
    """Looking up one appointment by ID."""
    appointment = AppointmentService.get_appointment(db, appointment_id)

    AuditService.log_action(
        db=db,
        staff_id=current_user.id,
        staff_username=current_user.username,
        action="VIEW_APPOINTMENT",
        resource=f"appointment:{appointment_id}",
        ip_address=request.client.host if request.client else "unknown",
        details=f"Viewed appointment {appointment_id}",
    )

    return appointment


@router.post(
    "",
    response_model=AppointmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Book a new appointment",
)
@limiter.limit("20/minute")
def create_appointment(
    request: Request,
    appointment_data: AppointmentCreate,
    db: Session = Depends(get_db),
    current_user: Staff = Depends(require_role("admin", "receptionist")),
) -> AppointmentResponse:
    """Booking a new appointment. Admin and receptionist only."""
    appointment = AppointmentService.create_appointment(
        db=db,
        patient_id=appointment_data.patient_id,
        clinic_id=appointment_data.clinic_id,
        appointment_date=appointment_data.appointment_date,
        appointment_type=appointment_data.appointment_type,
        notes=appointment_data.notes,
    )

    AuditService.log_action(
        db=db,
        staff_id=current_user.id,
        staff_username=current_user.username,
        action="BOOK_APPOINTMENT",
        resource=f"appointment:{appointment.id}",
        ip_address=request.client.host if request.client else "unknown",
        details=f"Booked appointment for patient {appointment_data.patient_id} at clinic {appointment_data.clinic_id}",
    )

    return appointment


@router.put(
    "/{appointment_id}",
    response_model=AppointmentResponse,
    summary="Update an existing appointment",
)
@limiter.limit("20/minute")
def update_appointment(
    request: Request,
    appointment_id: int,
    update_data: AppointmentUpdate,
    db: Session = Depends(get_db),
    current_user: Staff = Depends(require_role("admin", "doctor")),
) -> AppointmentResponse:
    """Updating appointment details. Admin and doctor only."""
    update_dict = update_data.model_dump(exclude_unset=True)

    appointment = AppointmentService.update_appointment(
        db=db,
        appointment_id=appointment_id,
        update_data=update_dict,
    )

    AuditService.log_action(
        db=db,
        staff_id=current_user.id,
        staff_username=current_user.username,
        action="UPDATE_APPOINTMENT",
        resource=f"appointment:{appointment_id}",
        ip_address=request.client.host if request.client else "unknown",
        details=f"Updated appointment {appointment_id}: {list(update_dict.keys())}",
    )

    return appointment


@router.patch(
    "/{appointment_id}/cancel",
    response_model=AppointmentResponse,
    summary="Cancel an appointment",
)
@limiter.limit("20/minute")
def cancel_appointment(
    request: Request,
    appointment_id: int,
    db: Session = Depends(get_db),
    current_user: Staff = Depends(require_role("admin", "receptionist")),
) -> AppointmentResponse:
    """Cancelling an appointment. Sets status to 'cancelled' but keeps the record."""
    appointment = AppointmentService.cancel_appointment(db, appointment_id)

    AuditService.log_action(
        db=db,
        staff_id=current_user.id,
        staff_username=current_user.username,
        action="CANCEL_APPOINTMENT",
        resource=f"appointment:{appointment_id}",
        ip_address=request.client.host if request.client else "unknown",
        details=f"Cancelled appointment {appointment_id}",
        severity="warning",
    )

    return appointment
