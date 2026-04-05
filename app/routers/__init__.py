# exporting all routers so main.py can register them
from app.routers.auth import router as auth_router
from app.routers.patients import router as patients_router
from app.routers.appointments import router as appointments_router
from app.routers.audit import router as audit_router

__all__ = [
    "auth_router",
    "patients_router",
    "appointments_router",
    "audit_router",
]
