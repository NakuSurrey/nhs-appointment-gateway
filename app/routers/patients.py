"""
Patient router — CRUD endpoints for patient records.

Endpoints:
    GET    /patients          → list all patients (paginated)
    GET    /patients/{id}     → get a single patient by ID
    POST   /patients          → create a new patient
    PUT    /patients/{id}     → update an existing patient
    DELETE /patients/{id}     → delete a patient record

Access control:
    → admin and doctor can view and create patients
    → admin can update and delete patients
    → receptionist cannot access patient records directly
"""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.patient import Patient
from app.models.staff import Staff
from app.schemas.patient import (
    PatientCreate,
    PatientUpdate,
    PatientResponse,
    PatientListResponse,
)
from app.security.rbac import require_role, get_current_user
from app.services.audit_service import AuditService
from app.security.rate_limiter import limiter

router = APIRouter(
    prefix="/patients",
    tags=["Patients"],
)


@router.get(
    "",
    response_model=PatientListResponse,
    summary="List all patients with pagination",
)
@limiter.limit("30/minute")
def list_patients(
    request: Request,
    page: int = 1,
    page_size: int = 20,
    search: str = None,
    db: Session = Depends(get_db),
    current_user: Staff = Depends(require_role("admin", "doctor")),
) -> PatientListResponse:
    """
    Returning a paginated list of patients.
    Optional search filter checks first_name, last_name, and nhs_number.
    """
    query = db.query(Patient)

    # applying search filter if provided
    if search:
        search_term = f"%{search}%"
        query = query.filter(
            (Patient.first_name.ilike(search_term))
            | (Patient.last_name.ilike(search_term))
            | (Patient.nhs_number.ilike(search_term))
        )

    total = query.count()

    patients = (
        query
        .order_by(Patient.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    # logging this access
    AuditService.log_action(
        db=db,
        staff_id=current_user.id,
        staff_username=current_user.username,
        action="VIEW_PATIENT_LIST",
        ip_address=request.client.host if request.client else "unknown",
        details=f"Listed patients — page {page}, returned {len(patients)} results",
    )

    return PatientListResponse(
        patients=patients,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{patient_id}",
    response_model=PatientResponse,
    summary="Get a single patient by ID",
)
@limiter.limit("30/minute")
def get_patient(
    request: Request,
    patient_id: int,
    db: Session = Depends(get_db),
    current_user: Staff = Depends(require_role("admin", "doctor")),
) -> PatientResponse:
    """Looking up one patient by their ID. Returns 404 if not found."""
    patient = db.query(Patient).filter(Patient.id == patient_id).first()

    if patient is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient with ID {patient_id} not found.",
        )

    # logging this access — important for security monitoring
    AuditService.log_action(
        db=db,
        staff_id=current_user.id,
        staff_username=current_user.username,
        action="VIEW_PATIENT",
        resource=f"patient:{patient_id}",
        ip_address=request.client.host if request.client else "unknown",
        details=f"Viewed patient record: {patient.first_name} {patient.last_name}",
    )

    return patient


@router.post(
    "",
    response_model=PatientResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new patient record",
)
@limiter.limit("20/minute")
def create_patient(
    request: Request,
    patient_data: PatientCreate,
    db: Session = Depends(get_db),
    current_user: Staff = Depends(require_role("admin", "doctor")),
) -> PatientResponse:
    """Creating a new patient. NHS number must be unique."""
    # checking if the NHS number already exists
    existing = (
        db.query(Patient)
        .filter(Patient.nhs_number == patient_data.nhs_number)
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A patient with NHS number {patient_data.nhs_number} already exists.",
        )

    # creating the patient record
    patient = Patient(**patient_data.model_dump())
    db.add(patient)
    db.commit()
    db.refresh(patient)

    # logging the creation
    AuditService.log_action(
        db=db,
        staff_id=current_user.id,
        staff_username=current_user.username,
        action="CREATE_PATIENT",
        resource=f"patient:{patient.id}",
        ip_address=request.client.host if request.client else "unknown",
        details=f"Created patient: {patient.first_name} {patient.last_name}",
    )

    return patient


@router.put(
    "/{patient_id}",
    response_model=PatientResponse,
    summary="Update an existing patient record",
)
@limiter.limit("20/minute")
def update_patient(
    request: Request,
    patient_id: int,
    update_data: PatientUpdate,
    db: Session = Depends(get_db),
    current_user: Staff = Depends(require_role("admin")),
) -> PatientResponse:
    """Updating patient details. Only admin can do this."""
    patient = db.query(Patient).filter(Patient.id == patient_id).first()

    if patient is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient with ID {patient_id} not found.",
        )

    # only updating fields that were actually sent (not None)
    update_dict = update_data.model_dump(exclude_unset=True)
    for field, value in update_dict.items():
        setattr(patient, field, value)

    db.commit()
    db.refresh(patient)

    # logging the update
    AuditService.log_action(
        db=db,
        staff_id=current_user.id,
        staff_username=current_user.username,
        action="UPDATE_PATIENT",
        resource=f"patient:{patient_id}",
        ip_address=request.client.host if request.client else "unknown",
        details=f"Updated fields: {list(update_dict.keys())}",
    )

    return patient


@router.delete(
    "/{patient_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a patient record",
)
@limiter.limit("10/minute")
def delete_patient(
    request: Request,
    patient_id: int,
    db: Session = Depends(get_db),
    current_user: Staff = Depends(require_role("admin")),
):
    """Deleting a patient record. Only admin can do this. Cascades to appointments."""
    patient = db.query(Patient).filter(Patient.id == patient_id).first()

    if patient is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient with ID {patient_id} not found.",
        )

    # logging before deletion — once deleted, we lose the patient data
    AuditService.log_action(
        db=db,
        staff_id=current_user.id,
        staff_username=current_user.username,
        action="DELETE_PATIENT",
        resource=f"patient:{patient_id}",
        ip_address=request.client.host if request.client else "unknown",
        details=f"Deleted patient: {patient.first_name} {patient.last_name}",
        severity="warning",
    )

    db.delete(patient)
    db.commit()
