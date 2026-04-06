"""
Audit log router — read-only endpoints for viewing security logs.

Endpoints:
    GET /audit/logs      → list audit logs (paginated, filterable)
    GET /audit/warnings  → get recent warning/critical entries

Access control:
    → admin ONLY — no other role can view audit logs
    → this is critical for security — a doctor should not be able to see
      who else accessed patient records
"""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.staff import Staff
from app.schemas.audit import AuditLogResponse, AuditLogListResponse
from app.services.audit_service import AuditService
from app.security.anomaly_detector import AnomalyDetector
from app.security.rbac import require_role
from app.security.rate_limiter import limiter

router = APIRouter(
    prefix="/audit",
    tags=["Audit Logs"],
)


@router.get(
    "/logs",
    response_model=AuditLogListResponse,
    summary="List audit logs with filters and pagination",
)
@limiter.limit("30/minute")
def list_audit_logs(
    request: Request,
    page: int = 1,
    page_size: int = 20,
    staff_username: str = None,
    action: str = None,
    severity: str = None,
    hours_back: int = None,
    db: Session = Depends(get_db),
    current_user: Staff = Depends(require_role("admin")),
) -> AuditLogListResponse:
    """
    Returning audit logs with optional filters.
    Only admins can access this endpoint.

    Filters:
        staff_username → show logs from one specific user
        action → show logs for one action type (e.g. "FAILED_LOGIN")
        severity → show logs of a specific severity ("normal", "warning", "critical")
        hours_back → show only logs from the last N hours
    """
    logs, total = AuditService.get_logs(
        db=db,
        page=page,
        page_size=page_size,
        staff_username=staff_username,
        action=action,
        severity=severity,
        hours_back=hours_back,
    )

    # logging the fact that someone viewed the audit logs — meta-audit
    AuditService.log_action(
        db=db,
        staff_id=current_user.id,
        staff_username=current_user.username,
        action="VIEW_AUDIT_LOGS",
        ip_address=request.client.host if request.client else "unknown",
        details=f"Viewed audit logs — page {page}, filters: user={staff_username}, action={action}, severity={severity}",
    )

    return AuditLogListResponse(
        logs=logs,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/warnings",
    response_model=list[AuditLogResponse],
    summary="Get recent security warnings and critical alerts",
)
@limiter.limit("30/minute")
def get_recent_warnings(
    request: Request,
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: Staff = Depends(require_role("admin")),
) -> list[AuditLogResponse]:
    """
    Returning the most recent warning and critical audit entries.
    The dashboard's security alerts panel calls this endpoint.
    """
    warnings = AuditService.get_recent_warnings(db=db, limit=limit)

    return warnings


@router.post(
    "/scan",
    summary="Run anomaly detection scan on audit logs",
)
@limiter.limit("5/minute")
def run_anomaly_scan(
    request: Request,
    db: Session = Depends(get_db),
    current_user: Staff = Depends(require_role("admin")),
) -> dict:
    """
    Manually triggering a full anomaly detection scan.
    Checks for out-of-hours access, high-volume queries, and failed login bursts.
    Updates severity on flagged entries and returns a report.
    Admin only.
    """
    report = AnomalyDetector.run_full_scan(db)

    AuditService.log_action(
        db=db,
        staff_id=current_user.id,
        staff_username=current_user.username,
        action="RUN_ANOMALY_SCAN",
        ip_address=request.client.host if request.client else "unknown",
        details=f"Manual scan — found {report['total_anomalies_found']} anomalies",
    )

    return report


@router.get(
    "/stats",
    summary="Get audit log statistics summary",
)
@limiter.limit("30/minute")
def get_audit_stats(
    request: Request,
    db: Session = Depends(get_db),
    current_user: Staff = Depends(require_role("admin")),
) -> dict:
    """
    Returning summary statistics about the audit logs.
    Shows counts by severity and top action types.
    The dashboard uses this for the security overview panel.
    """
    return AuditService.get_stats_summary(db)
