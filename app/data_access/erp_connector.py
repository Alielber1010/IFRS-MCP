"""
ERP Connector - Abstract interface for connecting to various ERP systems.
Supports REST APIs, OData, and SQL connections.
"""
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional
from app.config import settings
import logging

logger = logging.getLogger(__name__)


class ERPConnector(ABC):
    """Abstract base class for ERP connectors."""
    
    @abstractmethod
    def connect(self) -> bool:
        """Establish connection to ERP system."""
        pass
    
    @abstractmethod
    def disconnect(self):
        """Close connection to ERP system."""
        pass
    
    @abstractmethod
    def is_connected(self) -> bool:
        """Check if connection is active."""
        pass
    
    @abstractmethod
    def get_data(self, entity: str, filters: Optional[Dict] = None, limit: Optional[int] = None) -> List[Dict]:
        """Retrieve data from ERP system (read-only)."""
        pass
    
    @abstractmethod
    def query(self, query_string: str) -> List[Dict]:
        """Execute a query against the ERP system (read-only)."""
        pass


class RESTERPConnector(ERPConnector):
    """REST API connector for ERP systems."""
    
    def __init__(self, api_url: str, api_key: str):
        self.api_url = api_url
        self.api_key = api_key
        self.connected = False
    
    def connect(self) -> bool:
        """Establish connection to REST API."""
        try:
            import httpx
            response = httpx.get(
                f"{self.api_url}/health",
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=5.0
            )
            self.connected = response.status_code == 200
            logger.info(f"Connected to REST ERP at {self.api_url}")
            return self.connected
        except Exception as e:
            logger.error(f"Failed to connect to REST ERP: {e}")
            self.connected = False
            return False
    
    def disconnect(self):
        """Close connection."""
        self.connected = False
    
    def is_connected(self) -> bool:
        """Check connection status."""
        return self.connected
    
    def get_data(self, entity: str, filters: Optional[Dict] = None, limit: Optional[int] = None) -> List[Dict]:
        """Retrieve data via REST API."""
        if not self.connected:
            raise ConnectionError("Not connected to ERP system")
        
        try:
            import httpx
            params = {}
            if filters:
                params.update(filters)
            if limit:
                params["limit"] = limit
            
            response = httpx.get(
                f"{self.api_url}/api/{entity}",
                headers={"Authorization": f"Bearer {self.api_key}"},
                params=params,
                timeout=30.0
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error fetching data from REST ERP: {e}")
            raise
    
    def query(self, query_string: str) -> List[Dict]:
        """Execute query via REST API."""
        if not self.connected:
            raise ConnectionError("Not connected to ERP system")
        
        try:
            import httpx
            response = httpx.post(
                f"{self.api_url}/api/query",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={"query": query_string},
                timeout=30.0
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error executing query on REST ERP: {e}")
            raise


class DatabaseERPConnector(ERPConnector):
    """SQL database connector for ERP systems."""
    
    def __init__(self, database_url: str):
        self.database_url = database_url
        self.engine = None
        self.connected = False
    
    def connect(self) -> bool:
        """Establish database connection."""
        try:
            from sqlalchemy import create_engine, text
            self.engine = create_engine(self.database_url)
            # Test connection
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            self.connected = True
            logger.info(f"Connected to database ERP at {self.database_url}")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to database ERP: {e}")
            self.connected = False
            return False
    
    def disconnect(self):
        """Close database connection."""
        if self.engine:
            self.engine.dispose()
        self.connected = False
    
    def is_connected(self) -> bool:
        """Check connection status."""
        return self.connected
    
    def get_data(self, entity: str, filters: Optional[Dict] = None, limit: Optional[int] = None) -> List[Dict]:
        """Retrieve data via SQL query (read-only)."""
        if not self.connected:
            raise ConnectionError("Not connected to ERP system")
        
        try:
            from sqlalchemy import text
            query = f"SELECT * FROM {entity}"
            
            if filters:
                conditions = " AND ".join([f"{k} = :{k}" for k in filters.keys()])
                query += f" WHERE {conditions}"
            
            if limit:
                query += f" LIMIT {limit}"
            
            with self.engine.connect() as conn:
                result = conn.execute(text(query), filters or {})
                columns = result.keys()
                return [dict(zip(columns, row)) for row in result]
        except Exception as e:
            logger.error(f"Error fetching data from database ERP: {e}")
            raise
    
    def query(self, query_string: str) -> List[Dict]:
        """Execute SQL query (read-only, SELECT only)."""
        if not self.connected:
            raise ConnectionError("Not connected to ERP system")
        
        # Security: Only allow SELECT queries
        query_upper = query_string.strip().upper()
        if not query_upper.startswith("SELECT"):
            raise PermissionError("Only SELECT queries are allowed (read-only mode)")
        
        try:
            from sqlalchemy import text
            with self.engine.connect() as conn:
                result = conn.execute(text(query_string))
                columns = result.keys()
                return [dict(zip(columns, row)) for row in result]
        except Exception as e:
            logger.error(f"Error executing query on database ERP: {e}")
            raise


class LocalDatabaseConnector(ERPConnector):
    """Local database connector using SQLAlchemy models."""
    
    def __init__(self, db_session):
        self.db = db_session
        self.connected = True
    
    def connect(self) -> bool:
        """Always connected for local database."""
        return True
    
    def disconnect(self):
        """No-op for local database."""
        pass
    
    def is_connected(self) -> bool:
        """Always connected."""
        return True
    
    def get_data(self, entity: str, filters: Optional[Dict] = None, limit: Optional[int] = None) -> List[Dict]:
        """Retrieve data from local database."""
        from app.models.erp_models import (
            Department, Employee, Product, Order, OrderItem,
            FinancialTransaction, InventoryLog
        )
        
        model_map = {
            "departments": Department,
            "employees": Employee,
            "products": Product,
            "orders": Order,
            "order_items": OrderItem,
            "financial_transactions": FinancialTransaction,
            "inventory_logs": InventoryLog
        }
        
        if entity not in model_map:
            raise ValueError(f"Unknown entity: {entity}")
        
        model = model_map[entity]
        query = self.db.query(model)
        
        if filters:
            for key, value in filters.items():
                if hasattr(model, key):
                    query = query.filter(getattr(model, key) == value)
        
        if limit:
            query = query.limit(limit)
        
        results = query.all()
        return [self._model_to_dict(obj) for obj in results]
    
    def query(self, query_string: str) -> List[Dict]:
        """Execute SQL query on local database."""
        from sqlalchemy import text
        # Security: Only allow SELECT queries
        query_upper = query_string.strip().upper()
        if not query_upper.startswith("SELECT"):
            raise PermissionError("Only SELECT queries are allowed (read-only mode)")
        
        result = self.db.execute(text(query_string))
        columns = result.keys()
        return [dict(zip(columns, row)) for row in result]
    
    def _model_to_dict(self, obj):
        """Convert SQLAlchemy model to dictionary."""
        return {c.name: getattr(obj, c.name) for c in obj.__table__.columns}


def get_erp_connector(db_session=None) -> ERPConnector:
    """
    Factory function to get appropriate ERP connector based on configuration.
    """
    if settings.erp_connection_type == "rest" and settings.erp_api_url:
        connector = RESTERPConnector(settings.erp_api_url, settings.erp_api_key)
        connector.connect()
        return connector
    elif settings.erp_connection_type == "sql" and settings.erp_api_url:
        connector = DatabaseERPConnector(settings.erp_api_url)
        connector.connect()
        return connector
    else:
        # Default to local database
        if db_session is None:
            raise ValueError("db_session required for local database connector")
        return LocalDatabaseConnector(db_session)
