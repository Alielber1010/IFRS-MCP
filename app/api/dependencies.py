"""
API dependencies for FastAPI routes.
"""
from fastapi import Depends, Request
from sqlalchemy.orm import Session
from app.data_access.database import get_db
from app.security.auth import get_current_active_user
from app.models.user_models import User
from app.security.logging import AuditLogger
from typing import Optional


def get_audit_logger(db: Session = Depends(get_db)) -> AuditLogger:
    """Get audit logger instance."""
    return AuditLogger(db)


def get_client_ip(request: Request) -> str:
    """Extract client IP address from request."""
    if request.client:
        return request.client.host
    return "unknown"


def get_user_agent(request: Request) -> str:
    """Extract user agent from request."""
    return request.headers.get("user-agent", "unknown")
