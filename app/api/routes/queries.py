"""
Query endpoints for natural language queries.
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
import time

from app.data_access.database import get_db
from app.data_access.erp_connector import get_erp_connector
from app.llm.query_processor import QueryProcessor
from app.llm.llm_service import LLMService
from app.llm.prompt_builder import PromptBuilder
from app.preprocessing.transformer import DataTransformer
from app.preprocessing.aggregator import DataAggregator
from app.preprocessing.data_masker import DataMasker
from app.security.auth import get_current_active_user, get_current_user
from app.security.logging import AuditLogger
from app.security.permissions import Role, Permission
from app.models.user_models import User
from app.api.dependencies import get_audit_logger, get_client_ip, get_user_agent

router = APIRouter(prefix="/queries", tags=["queries"])

query_processor = QueryProcessor()
llm_service = LLMService()


class QueryRequest(BaseModel):
    """Query request model."""
    query: str
    format: Optional[str] = "natural"  # natural, json, csv, markdown


class QueryResponse(BaseModel):
    """Query response model."""
    answer: str
    data: Optional[dict] = None
    sources: list = []
    execution_time_ms: int


@router.post("", response_model=QueryResponse)
async def process_query(
    request: QueryRequest,
    client_request: Request,
    current_user: Optional[User] = Depends(get_current_user),
    db: Session = Depends(get_db),
    audit_logger: AuditLogger = Depends(get_audit_logger)
):
    """Process a natural language query."""
    start_time = time.time()
    
    # Check permission
    if current_user and not Role.has_permission(current_user, Permission.QUERY_LLM):
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    try:
        # Process query intent
        intent = query_processor.process_query(request.query)
        
        if not intent.get("entity_type"):
            # If we can't determine entity type, ask LLM directly
            response_text = llm_service.generate_response(
                f"Answer this question about ERP data: {request.query}"
            )
            
            execution_time = int((time.time() - start_time) * 1000)
            
            # Log query
            audit_logger.log_query(
                query_text=request.query,
                query_type="natural_language",
                user_id=current_user.id if current_user else None,
                response_text=response_text,
                execution_time_ms=execution_time,
                success=True,
                ip_address=get_client_ip(client_request),
                user_agent=get_user_agent(client_request)
            )
            
            return QueryResponse(
                answer=response_text,
                sources=[],
                execution_time_ms=execution_time
            )
        
        # Get ERP connector
        erp_connector = get_erp_connector(db_session=db)
        
        # Check entity access permission
        if current_user and not Role.can_access_entity(current_user, intent["entity_type"]):
            raise HTTPException(status_code=403, detail=f"Access denied to {intent['entity_type']}")
        
        # Fetch data
        filters = intent.get("filters", {})
        limit = intent.get("limit")
        
        raw_data = erp_connector.get_data(
            entity=intent["entity_type"],
            filters=filters if filters else None,
            limit=limit
        )
        
        # Apply time period filter if specified
        if intent.get("time_period"):
            from app.preprocessing.transformer import DataTransformer
            date_field = "order_date" if intent["entity_type"] == "orders" else "created_at"
            raw_data = DataTransformer.filter_by_date_range(
                raw_data,
                date_field,
                intent["time_period"].get("start"),
                intent["time_period"].get("end")
            )
        
        # Mask sensitive data
        masked_data = DataMasker.mask_data(raw_data)
        
        # Transform data based on format
        if request.format == "json":
            formatted_data = DataTransformer.to_json(masked_data)
        elif request.format == "csv":
            formatted_data = DataTransformer.to_csv(masked_data)
        elif request.format == "markdown":
            formatted_data = DataTransformer.to_markdown_table(masked_data)
        else:
            formatted_data = DataTransformer.to_natural_language_summary(
                masked_data,
                intent["entity_type"]
            )
        
        # Build prompt and get LLM response
        prompt = PromptBuilder.build_query_prompt(
            request.query,
            formatted_data
        )
        
        llm_response = llm_service.generate_response(prompt)
        
        execution_time = int((time.time() - start_time) * 1000)
        
        # Log query
        audit_logger.log_query(
            query_text=request.query,
            query_type="natural_language",
            user_id=current_user.id if current_user else None,
            response_text=llm_response,
            data_sources=[intent["entity_type"]],
            execution_time_ms=execution_time,
            success=True,
            ip_address=get_client_ip(client_request) if client_request else None,
            user_agent=get_user_agent(client_request) if client_request else None
        )
        
        return QueryResponse(
            answer=llm_response,
            data={"raw_count": len(raw_data), "entity_type": intent["entity_type"]},
            sources=[intent["entity_type"]],
            execution_time_ms=execution_time
        )
    
    except Exception as e:
        execution_time = int((time.time() - start_time) * 1000)
        
        # Log error
        audit_logger.log_query(
            query_text=request.query,
            query_type="natural_language",
            user_id=current_user.id if current_user else None,
            execution_time_ms=execution_time,
            success=False,
            error_message=str(e),
            ip_address=get_client_ip(client_request) if client_request else None,
            user_agent=get_user_agent(client_request) if client_request else None
        )
        
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")


@router.get("/history")
async def get_query_history(
    limit: int = 50,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
    audit_logger: AuditLogger = Depends(get_audit_logger)
):
    """Get query history for current user."""
    if not Role.has_permission(current_user, Permission.VIEW_AUDIT_LOG):
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    history = audit_logger.get_query_history(
        user_id=current_user.id,
        limit=limit
    )
    
    return {
        "queries": [
            {
                "id": q.id,
                "query_text": q.query_text,
                "query_type": q.query_type,
                "success": q.success,
                "execution_time_ms": q.execution_time_ms,
                "created_at": q.created_at.isoformat()
            }
            for q in history
        ]
    }
