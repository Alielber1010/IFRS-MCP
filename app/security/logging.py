"""
Audit logging for queries and system access.
"""
from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from app.models.user_models import QueryLog
from app.config import settings
import logging
import json

logger = logging.getLogger(__name__)


class AuditLogger:
    """Audit logging service for tracking all LLM queries and data access."""
    
    def __init__(self, db: Session):
        self.db = db
        self.enabled = settings.enable_audit_log
    
    def log_query(
        self,
        query_text: str,
        query_type: str,
        user_id: Optional[int] = None,
        response_text: Optional[str] = None,
        data_sources: Optional[list] = None,
        execution_time_ms: Optional[int] = None,
        success: bool = True,
        error_message: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ):
        """Log a query to the audit log."""
        if not self.enabled:
            return
        
        try:
            log_entry = QueryLog(
                user_id=user_id,
                query_text=query_text,
                query_type=query_type,
                response_text=response_text[:5000] if response_text else None,  # Limit length
                data_sources_accessed=",".join(data_sources) if data_sources else None,
                execution_time_ms=execution_time_ms,
                success=success,
                error_message=error_message,
                ip_address=ip_address,
                user_agent=user_agent,
                created_at=datetime.utcnow()
            )
            
            self.db.add(log_entry)
            self.db.commit()
            
            # Also log to file
            logger.info(f"Query logged: {query_text[:100]}... (User: {user_id}, Success: {success})")
        except Exception as e:
            logger.error(f"Error logging query: {e}")
            # Don't fail the request if logging fails
            self.db.rollback()
    
    def get_query_history(
        self,
        user_id: Optional[int] = None,
        limit: int = 100,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> list:
        """Retrieve query history."""
        query = self.db.query(QueryLog)
        
        if user_id:
            query = query.filter(QueryLog.user_id == user_id)
        
        if start_date:
            query = query.filter(QueryLog.created_at >= start_date)
        
        if end_date:
            query = query.filter(QueryLog.created_at <= end_date)
        
        return query.order_by(QueryLog.created_at.desc()).limit(limit).all()


def setup_logging():
    """Setup application logging."""
    import os
    
    log_dir = os.path.dirname(settings.log_file)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    logging.basicConfig(
        level=getattr(logging, settings.log_level),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(settings.log_file),
            logging.StreamHandler()
        ]
    )
