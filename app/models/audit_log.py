"""
Defines the AuditLog table.
Every single action taken through the API gets recorded here.
This is the backbone of the security monitoring system.

The anomaly detector (Phase 3) scans this table looking for:
    → out-of-hours access (between 6pm and 8am)
    → unusually high query volume from one user
    → access to records outside a user's assigned clinic
"""

from sqlalchemy import Column, Integer, String, DateTime, Text
from sqlalchemy.sql import func
from app.database import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    # primary key — unique log entry ID
    id = Column(Integer, primary_key=True, index=True)

    # which staff member performed the action — stores their user ID
    staff_id = Column(Integer, nullable=False, index=True)

    # the username at the time of the action — stored separately in case
    # the staff record is changed later, the log still shows who did it
    staff_username = Column(String(50), nullable=False)

    # what action was performed — "VIEW_PATIENT", "BOOK_APPOINTMENT",
    # "CANCEL_APPOINTMENT", "LOGIN", "FAILED_LOGIN", etc.
    action = Column(String(100), nullable=False, index=True)

    # which resource was accessed — "patient:42", "appointment:108", etc.
    resource = Column(String(200), nullable=True)

    # the IP address the request came from — useful for tracking suspicious locations
    ip_address = Column(String(45), nullable=True)

    # extra details about what happened — stored as free text
    details = Column(Text, nullable=True)

    # whether this action was flagged as suspicious by the anomaly detector
    # "normal", "warning", "critical"
    severity = Column(String(20), nullable=False, default="normal")

    # exact timestamp — when this action happened
    # indexed because the anomaly detector queries by time range
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        index=True,
    )

    def __repr__(self) -> str:
        return (
            f"<AuditLog(id={self.id}, staff='{self.staff_username}', "
            f"action='{self.action}', severity='{self.severity}')>"
        )
