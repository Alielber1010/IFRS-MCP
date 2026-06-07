"""
API client for external ERP systems (REST, OData, etc.).
"""
import httpx
from typing import Dict, List, Optional, Any
from app.config import settings
import logging

logger = logging.getLogger(__name__)


class ERPAPIClient:
    """Generic API client for ERP systems."""
    
    def __init__(self, base_url: str, api_key: str, timeout: int = 30):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self.client = httpx.Client(
            base_url=self.base_url,
            headers={"Authorization": f"Bearer {self.api_key}"},
            timeout=self.timeout
        )
    
    def get(self, endpoint: str, params: Optional[Dict] = None) -> Any:
        """GET request to ERP API."""
        try:
            response = self.client.get(endpoint, params=params)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            logger.error(f"API GET error: {e}")
            raise
    
    def post(self, endpoint: str, data: Optional[Dict] = None) -> Any:
        """POST request to ERP API (read-only queries only)."""
        try:
            response = self.client.post(endpoint, json=data)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            logger.error(f"API POST error: {e}")
            raise
    
    def close(self):
        """Close HTTP client."""
        self.client.close()


class ODataClient:
    """OData client for ERP systems supporting OData protocol."""
    
    def __init__(self, base_url: str, api_key: str):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.client = httpx.Client(
            headers={"Authorization": f"Bearer {self.api_key}"},
            timeout=30.0
        )
    
    def query(self, entity: str, filters: Optional[Dict] = None, select: Optional[List[str]] = None, 
              orderby: Optional[str] = None, top: Optional[int] = None) -> List[Dict]:
        """Query OData entity."""
        url = f"{self.base_url}/{entity}"
        params = {}
        
        if filters:
            filter_str = " and ".join([f"{k} eq '{v}'" for k, v in filters.items()])
            params["$filter"] = filter_str
        
        if select:
            params["$select"] = ",".join(select)
        
        if orderby:
            params["$orderby"] = orderby
        
        if top:
            params["$top"] = str(top)
        
        try:
            response = self.client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            return data.get("value", [])
        except httpx.HTTPError as e:
            logger.error(f"OData query error: {e}")
            raise
    
    def close(self):
        """Close HTTP client."""
        self.client.close()
