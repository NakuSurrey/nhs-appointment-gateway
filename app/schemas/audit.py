"""
Pydantic schemas for audit log data — response shapes only.

Audit logs are read-only through the API.
They are written automatically by the middleware (Phase 3) and the services layer.
No one can create or edit audit logs through the API — they are tamper-proof.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class AuditLogResponse(BaseModel):
    """Shape of a single audit log entry returned by the API."""
    id: int
    staff_id: int
    staff_username: str
    action: str
    resource: Optional[str]
    ip_address: Optional[str]
    details: Optional[str]
    severity: str
    created_at: Optional[datetime]

    class Config:
        from_attributes = True


class AuditLogListResponse(BaseModel):
    """Wrapping a list of audit logs with pagination metadata."""
    logs: list[AuditLogResponse]
    total: int
    page: int
    page_size: int
