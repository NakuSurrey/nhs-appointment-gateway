"""
Handles reading and writing audit log entries.

Every action in the system gets logged here — who did what, when, and from where.
The anomaly detector (Phase 3) reads from these logs to find suspicious activity.

Writing is done by:
    → the routers (login attempts)
    → the middleware (every API request — added in Phase 3)

Reading is done by:
    → the audit router (admin-only endpoint)
    → the anomaly detector (Phase 3)
    → the dashboard (Phase 4)
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy import desc, func

from app.models.audit_log import AuditLog


class AuditService:
    """All audit log operations are grouped here."""

    @staticmethod
    def log_action(
        db: Session,
        staff_id: int,
        staff_username: str,
        action: str,
        resource: Optional[str] = None,
        ip_address: Optional[str] = None,
        details: Optional[str] = None,
        severity: str = "normal",
    ) -> AuditLog:
        """
        Writing a new entry to the audit log.

        The flow:
            Step 1 → create an AuditLog object with all the details
            Step 2 → add it to the database session
            Step 3 → commit the session to save it
            Step 4 → return the created log entry
        """
        log_entry = AuditLog(
            staff_id=staff_id,
            staff_username=staff_username,
            action=action,
            resource=resource,
            ip_address=ip_address,
            details=details,
            severity=severity,
        )

        db.add(log_entry)
        db.commit()
        db.refresh(log_entry)
        return log_entry

    @staticmethod
    def get_logs(
        db: Session,
        page: int = 1,
        page_size: int = 20,
        staff_username: Optional[str] = None,
        action: Optional[str] = None,
        severity: Optional[str] = None,
        hours_back: Optional[int] = None,
    ) -> tuple[list[AuditLog], int]:
        """
        Querying audit logs with optional filters and pagination.

        The flow:
            Step 1 → start with a base query on the audit_logs table
            Step 2 → apply any filters the client requested
            Step 3 → count the total matching rows (for pagination metadata)
            Step 4 → apply pagination (offset + limit)
            Step 5 → return the list of logs and the total count

        Returns:
            A tuple of (list of AuditLog objects, total count).
        """
        query = db.query(AuditLog)

        # applying filters — each one narrows the results
        if staff_username:
            query = query.filter(AuditLog.staff_username == staff_username)

        if action:
            query = query.filter(AuditLog.action == action)

        if severity:
            query = query.filter(AuditLog.severity == severity)

        if hours_back:
            cutoff = datetime.now(timezone.utc) - timedelta(hours=hours_back)
            query = query.filter(AuditLog.created_at >= cutoff)

        # counting total results before pagination
        total = query.count()

        # sorting by newest first, then applying pagination
        logs = (
            query
            .order_by(desc(AuditLog.created_at))
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )

        return logs, total

    @staticmethod
    def get_recent_warnings(
        db: Session,
        limit: int = 10,
    ) -> list[AuditLog]:
        """
        Getting the most recent warning and critical entries.
        The dashboard shows these in the security alerts panel.
        """
        return (
            db.query(AuditLog)
            .filter(AuditLog.severity.in_(["warning", "critical"]))
            .order_by(desc(AuditLog.created_at))
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_stats_summary(db: Session) -> dict:
        """
        Building a summary of audit log activity for the dashboard.
        Shows counts by severity and by action type.
        """
        total = db.query(AuditLog).count()

        normal_count = (
            db.query(AuditLog).filter(AuditLog.severity == "normal").count()
        )
        warning_count = (
            db.query(AuditLog).filter(AuditLog.severity == "warning").count()
        )
        critical_count = (
            db.query(AuditLog).filter(AuditLog.severity == "critical").count()
        )

        # counting by action type
        action_counts = (
            db.query(
                AuditLog.action,
                func.count(AuditLog.id).label("count"),
            )
            .group_by(AuditLog.action)
            .order_by(desc(func.count(AuditLog.id)))
            .limit(10)
            .all()
        )

        return {
            "total_entries": total,
            "by_severity": {
                "normal": normal_count,
                "warning": warning_count,
                "critical": critical_count,
            },
            "top_actions": [
                {"action": action, "count": count}
                for action, count in action_counts
            ],
        }
