"""
Query Processor - Understands and processes natural language queries.
"""
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import re
import logging

logger = logging.getLogger(__name__)


# Query patterns
PATTERNS = {
    "inventory": [
        r"inventory", r"stock", r"products?", r"quantity", r"supply"
    ],
    "orders": [
        r"orders?", r"sales", r"purchases?", r"transactions?"
    ],
    "delayed": [
        r"delayed", r"late", r"overdue", r"delay"
    ],
    "revenue": [
        r"revenue", r"sales", r"income", r"earnings", r"profit"
    ],
    "employees": [
        r"employees?", r"staff", r"workers?", r"personnel"
    ],
    "top": [
        r"top\s+\d+", r"best", r"highest", r"most"
    ],
    "time_period": [
        r"last\s+(month|quarter|year|week)", r"this\s+(month|quarter|year|week)",
        r"q[1-4]", r"\d{4}"
    ]
}


class QueryProcessor:
    """Processes natural language queries and extracts intent."""
    
    def __init__(self):
        self.compiled_patterns = {
            key: [re.compile(pattern, re.IGNORECASE) for pattern in patterns]
            for key, patterns in PATTERNS.items()
        }
    
    def process_query(self, query: str) -> Dict[str, Any]:
        """Process a natural language query and extract intent."""
        query_lower = query.lower()
        
        intent = {
            "original_query": query,
            "entity_type": None,
            "filters": {},
            "aggregation": None,
            "time_period": None,
            "limit": None,
            "sort_by": None,
            "sort_order": "desc"
        }
        
        # Detect entity type
        if any(pattern.search(query_lower) for pattern in self.compiled_patterns["inventory"]):
            intent["entity_type"] = "products"
        elif any(pattern.search(query_lower) for pattern in self.compiled_patterns["orders"]):
            intent["entity_type"] = "orders"
        elif any(pattern.search(query_lower) for pattern in self.compiled_patterns["employees"]):
            intent["entity_type"] = "employees"
        
        # Detect time period
        time_match = None
        for pattern in self.compiled_patterns["time_period"]:
            match = pattern.search(query_lower)
            if match:
                time_match = match.group()
                break
        
        if time_match:
            intent["time_period"] = self._parse_time_period(time_match)
        
        # Detect "top N" queries
        top_match = re.search(r"top\s+(\d+)", query_lower)
        if top_match:
            intent["limit"] = int(top_match.group(1))
        
        # Detect delayed orders
        if any(pattern.search(query_lower) for pattern in self.compiled_patterns["delayed"]):
            intent["filters"]["is_delayed"] = 1
            if not intent["entity_type"]:
                intent["entity_type"] = "orders"
        
        # Detect revenue queries
        if any(pattern.search(query_lower) for pattern in self.compiled_patterns["revenue"]):
            intent["entity_type"] = "financial_transactions"
            intent["filters"]["transaction_type"] = "revenue"
        
        # Detect aggregation requests
        if "sum" in query_lower or "total" in query_lower:
            intent["aggregation"] = "sum"
        elif "average" in query_lower or "avg" in query_lower:
            intent["aggregation"] = "avg"
        elif "count" in query_lower:
            intent["aggregation"] = "count"
        
        return intent
    
    def _parse_time_period(self, period_str: str) -> Dict[str, datetime]:
        """Parse time period string into date range."""
        now = datetime.now()
        period_lower = period_str.lower()
        
        if "last month" in period_lower:
            start = (now.replace(day=1) - timedelta(days=1)).replace(day=1)
            end = now.replace(day=1) - timedelta(days=1)
        elif "this month" in period_lower:
            start = now.replace(day=1)
            end = now
        elif "last quarter" in period_lower:
            current_quarter = (now.month - 1) // 3
            if current_quarter == 0:
                start = datetime(now.year - 1, 10, 1)
                end = datetime(now.year - 1, 12, 31)
            else:
                start = datetime(now.year, (current_quarter - 1) * 3 + 1, 1)
                end = datetime(now.year, current_quarter * 3, 28)
        elif "this quarter" in period_lower:
            current_quarter = (now.month - 1) // 3
            start = datetime(now.year, current_quarter * 3 + 1, 1)
            end = now
        elif "last year" in period_lower:
            start = datetime(now.year - 1, 1, 1)
            end = datetime(now.year - 1, 12, 31)
        elif "this year" in period_lower:
            start = datetime(now.year, 1, 1)
            end = now
        elif "last week" in period_lower:
            start = now - timedelta(days=now.weekday() + 7)
            end = now - timedelta(days=now.weekday() + 1)
        elif "this week" in period_lower:
            start = now - timedelta(days=now.weekday())
            end = now
        else:
            # Default to last month
            start = (now.replace(day=1) - timedelta(days=1)).replace(day=1)
            end = now.replace(day=1) - timedelta(days=1)
        
        return {"start": start, "end": end}
    
    def build_database_query(self, intent: Dict[str, Any]) -> Optional[str]:
        """Build SQL query from intent (if using SQL connector)."""
        if not intent.get("entity_type"):
            return None
        
        entity = intent["entity_type"]
        query = f"SELECT * FROM {entity}"
        
        conditions = []
        if intent.get("filters"):
            for key, value in intent["filters"].items():
                conditions.append(f"{key} = {value}")
        
        if intent.get("time_period"):
            period = intent["time_period"]
            date_field = "order_date" if entity == "orders" else "created_at"
            if period.get("start"):
                conditions.append(f"{date_field} >= '{period['start'].isoformat()}'")
            if period.get("end"):
                conditions.append(f"{date_field} <= '{period['end'].isoformat()}'")
        
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        
        if intent.get("limit"):
            query += f" LIMIT {intent['limit']}"
        
        return query
