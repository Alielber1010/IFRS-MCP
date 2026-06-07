"""
Data aggregation functions for summarizing ERP data.
"""
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from collections import defaultdict
import logging

logger = logging.getLogger(__name__)


class DataAggregator:
    """Aggregates and summarizes ERP data."""
    
    @staticmethod
    def aggregate_orders_by_period(orders: List[Dict], period: str = "month") -> Dict[str, Any]:
        """Aggregate orders by time period."""
        if not orders:
            return {}
        
        aggregated = defaultdict(lambda: {"count": 0, "total_amount": 0.0, "delayed": 0})
        
        for order in orders:
            order_date = order.get("order_date")
            if not order_date:
                continue
            
            if isinstance(order_date, str):
                try:
                    order_date = datetime.fromisoformat(order_date.replace("Z", "+00:00"))
                except:
                    continue
            
            if period == "month":
                key = order_date.strftime("%Y-%m")
            elif period == "quarter":
                quarter = (order_date.month - 1) // 3 + 1
                key = f"{order_date.year}-Q{quarter}"
            elif period == "year":
                key = str(order_date.year)
            elif period == "week":
                key = order_date.strftime("%Y-W%W")
            else:
                key = order_date.strftime("%Y-%m-%d")
            
            aggregated[key]["count"] += 1
            aggregated[key]["total_amount"] += order.get("total_amount", 0.0)
            if order.get("is_delayed", 0) == 1:
                aggregated[key]["delayed"] += 1
        
        return dict(aggregated)
    
    @staticmethod
    def aggregate_inventory_issues(inventory_logs: List[Dict]) -> Dict[str, Any]:
        """Aggregate inventory issues from logs."""
        if not inventory_logs:
            return {}
        
        issues = {
            "low_stock": [],
            "out_of_stock": [],
            "overstock": [],
            "issues_by_product": defaultdict(int)
        }
        
        for log in inventory_logs:
            if log.get("change_type") == "issue":
                product_id = log.get("product_id")
                if product_id:
                    issues["issues_by_product"][product_id] += 1
        
        return issues
    
    @staticmethod
    def get_top_items(data: List[Dict], sort_field: str, limit: int = 5, 
                     reverse: bool = True) -> List[Dict]:
        """Get top N items sorted by a field."""
        if not data:
            return []
        
        sorted_data = sorted(
            data,
            key=lambda x: x.get(sort_field, 0),
            reverse=reverse
        )
        
        return sorted_data[:limit]
    
    @staticmethod
    def calculate_revenue_by_department(transactions: List[Dict], 
                                       departments: List[Dict]) -> Dict[str, float]:
        """Calculate revenue by department."""
        dept_map = {dept["id"]: dept["name"] for dept in departments}
        
        revenue = defaultdict(float)
        
        for transaction in transactions:
            if transaction.get("transaction_type") == "revenue":
                dept_id = transaction.get("department_id")
                dept_name = dept_map.get(dept_id, "Unknown")
                revenue[dept_name] += transaction.get("amount", 0.0)
        
        return dict(revenue)
    
    @staticmethod
    def summarize_delayed_orders(orders: List[Dict]) -> Dict[str, Any]:
        """Summarize delayed orders."""
        delayed = [o for o in orders if o.get("is_delayed", 0) == 1]
        
        summary = {
            "total_delayed": len(delayed),
            "total_orders": len(orders),
            "delay_percentage": (len(delayed) / len(orders) * 100) if orders else 0,
            "total_delayed_amount": sum(o.get("total_amount", 0) for o in delayed),
            "delayed_by_department": defaultdict(int)
        }
        
        for order in delayed:
            dept_id = order.get("department_id")
            if dept_id:
                summary["delayed_by_department"][dept_id] += 1
        
        summary["delayed_by_department"] = dict(summary["delayed_by_department"])
        
        return summary
    
    @staticmethod
    def aggregate_inventory_status(products: List[Dict]) -> Dict[str, Any]:
        """Aggregate inventory status."""
        if not products:
            return {}
        
        status = {
            "total_products": len(products),
            "total_quantity": sum(p.get("quantity_in_stock", 0) for p in products),
            "low_stock": [],
            "out_of_stock": [],
            "healthy_stock": []
        }
        
        for product in products:
            quantity = product.get("quantity_in_stock", 0)
            reorder_level = product.get("reorder_level", 10)
            
            if quantity == 0:
                status["out_of_stock"].append(product)
            elif quantity <= reorder_level:
                status["low_stock"].append(product)
            else:
                status["healthy_stock"].append(product)
        
        return status
    
    @staticmethod
    def create_time_series(data: List[Dict], date_field: str, 
                          value_field: str, period: str = "day") -> List[Dict]:
        """Create time series data."""
        if not data:
            return []
        
        time_series = defaultdict(float)
        
        for record in data:
            date = record.get(date_field)
            value = record.get(value_field, 0)
            
            if not date:
                continue
            
            if isinstance(date, str):
                try:
                    date = datetime.fromisoformat(date.replace("Z", "+00:00"))
                except:
                    continue
            
            if period == "day":
                key = date.strftime("%Y-%m-%d")
            elif period == "month":
                key = date.strftime("%Y-%m")
            elif period == "quarter":
                quarter = (date.month - 1) // 3 + 1
                key = f"{date.year}-Q{quarter}"
            else:
                key = date.strftime("%Y-%m-%d")
            
            time_series[key] += value
        
        return [
            {"date": k, "value": v}
            for k, v in sorted(time_series.items())
        ]
