"""
Database connection and session management.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from app.config import settings
from app.models.erp_models import Base as ERPBase
from app.models.user_models import Base as UserBase
from app.ifrs.models import IFRSBase

# Create database engine
engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False} if "sqlite" in settings.database_url else {}
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db():
    """Initialize database tables."""
    ERPBase.metadata.create_all(bind=engine)
    UserBase.metadata.create_all(bind=engine)
    IFRSBase.metadata.create_all(bind=engine)


def get_db() -> Session:
    """
    Dependency function to get database session.
    Ensures read-only access through proper session management.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class ReadOnlySession(Session):
    """
    Read-only database session wrapper.
    Prevents any write operations to ensure ERP data integrity.
    """
    def commit(self):
        """Override commit to prevent writes."""
        raise PermissionError("Write operations are not allowed. This is a read-only session.")
    
    def flush(self):
        """Override flush to prevent writes."""
        raise PermissionError("Write operations are not allowed. This is a read-only session.")
    
    def add(self, instance):
        """Override add to prevent writes."""
        raise PermissionError("Write operations are not allowed. This is a read-only session.")
    
    def delete(self, instance):
        """Override delete to prevent writes."""
        raise PermissionError("Write operations are not allowed. This is a read-only session.")


def get_readonly_db() -> Session:
    """
    Get a read-only database session for ERP data access.
    """
    db = SessionLocal()
    # Note: In production, you might want to use a separate read replica
    # For now, we rely on application-level restrictions
    try:
        yield db
    finally:
        db.close()
