"""
Data access endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional, List
from datetime import datetime

from app.data_access.database import get_db
from app.data_access.erp_connector import get_erp_connector
from app.preprocessing.data_masker import DataMasker
from app.security.auth import get_current_active_user
from app.security.permissions import Role
from app.models.user_models import User

router = APIRouter(prefix="/data", tags=["data"])


@router.get("/{entity_type}")
async def get_erp_data(
    entity_type: str,
    limit: Optional[int] = Query(None, ge=1, le=1000),
    filters: Optional[str] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get data from ERP system."""
    # Check permission
    if not Role.can_access_entity(current_user, entity_type):
        raise HTTPException(status_code=403, detail=f"Access denied to {entity_type}")
    
    # Parse filters
    filter_dict = {}
    if filters:
        try:
            import json
            filter_dict = json.loads(filters)
        except:
            pass
    
    # Get ERP connector
    erp_connector = get_erp_connector(db_session=db)
    
    try:
        # Fetch data
        raw_data = erp_connector.get_data(
            entity=entity_type,
            filters=filter_dict if filter_dict else None,
            limit=limit
        )
        
        # Mask sensitive data
        masked_data = DataMasker.mask_data(raw_data)
        
        return {
            "entity_type": entity_type,
            "count": len(masked_data),
            "data": masked_data
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching data: {str(e)}")


@router.get("/inventory/status")
async def get_inventory_status(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get inventory status summary."""
    if not Role.can_access_entity(current_user, "products"):
        raise HTTPException(status_code=403, detail="Access denied")
    
    erp_connector = get_erp_connector(db_session=db)
    
    try:
        products = erp_connector.get_data(entity="products")
        
        from app.preprocessing.aggregator import DataAggregator
        status = DataAggregator.aggregate_inventory_status(products)
        
        # Mask sensitive data
        if "low_stock" in status:
            status["low_stock"] = DataMasker.mask_data(status["low_stock"])
        if "out_of_stock" in status:
            status["out_of_stock"] = DataMasker.mask_data(status["out_of_stock"])
        
        return status
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching inventory status: {str(e)}")


@router.get("/orders/delayed")
async def get_delayed_orders(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get delayed orders summary."""
    if not Role.can_access_entity(current_user, "orders"):
        raise HTTPException(status_code=403, detail="Access denied")
    
    erp_connector = get_erp_connector(db_session=db)
    
    try:
        orders = erp_connector.get_data(entity="orders", filters={"is_delayed": 1})
        
        from app.preprocessing.aggregator import DataAggregator
        summary = DataAggregator.summarize_delayed_orders(orders)
        
        # Mask sensitive data
        masked_orders = DataMasker.mask_data(orders)
        summary["delayed_orders"] = masked_orders
        
        return summary
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching delayed orders: {str(e)}")
