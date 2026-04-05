"""
Defines the Staff table.
Each row is one staff member — a doctor, receptionist, or admin.
The role field drives RBAC (Role-Based Access Control).
Admins can see everything. Doctors can see their clinic's data. Receptionists can only book.
"""

from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.sql import func
from app.database import Base


class Staff(Base):
    __tablename__ = "staff"

    # primary key — unique staff ID
    id = Column(Integer, primary_key=True, index=True)

    # login username — must be unique, used for authentication
    username = Column(String(50), unique=True, nullable=False, index=True)

    # hashed password — never storing plain text passwords
    # bcrypt produces a 60-character hash, giving it 255 for safety
    hashed_password = Column(String(255), nullable=False)

    # full display name
    full_name = Column(String(150), nullable=False)

    # role — controls what this user can and cannot do
    # allowed values: "admin", "doctor", "receptionist"
    role = Column(String(20), nullable=False, default="receptionist")

    # work email — used for contact and notifications
    email = Column(String(150), unique=True, nullable=False)

    # whether this account is active — disabled accounts cannot log in
    is_active = Column(Boolean, default=True, nullable=False)

    # when this account was created
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self) -> str:
        return f"<Staff(id={self.id}, username='{self.username}', role='{self.role}')>"
