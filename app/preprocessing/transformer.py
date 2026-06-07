"""
Data transformation utilities for converting ERP data to LLM-friendly formats.
"""
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import pandas as pd
import json
import logging

logger = logging.getLogger(__name__)


class DataTransformer:
    """Transforms raw ERP data into structured formats."""
    
    @staticmethod
    def to_json(data: List[Dict]) -> str:
        """Convert data to JSON string."""
        try:
            return json.dumps(data, default=str, indent=2)
        except Exception as e:
            logger.error(f"Error converting to JSON: {e}")
            return "[]"
    
    @staticmethod
    def to_csv(data: List[Dict]) -> str:
        """Convert data to CSV string."""
        try:
            if not data:
                return ""
            df = pd.DataFrame(data)
            return df.to_csv(index=False)
        except Exception as e:
            logger.error(f"Error converting to CSV: {e}")
            return ""
    
    @staticmethod
    def to_markdown_table(data: List[Dict]) -> str:
        """Convert data to markdown table format."""
        try:
            if not data:
                return "No data available."
            
            df = pd.DataFrame(data)
            
            # Create markdown table
            markdown = "| " + " | ".join(df.columns) + " |\n"
            markdown += "| " + " | ".join(["---"] * len(df.columns)) + " |\n"
            
            for _, row in df.iterrows():
                markdown += "| " + " | ".join([str(val) for val in row.values]) + " |\n"
            
            return markdown
        except Exception as e:
            logger.error(f"Error converting to markdown: {e}")
            return "Error formatting data."
    
    @staticmethod
    def to_natural_language_summary(data: List[Dict], entity_type: str) -> str:
        """Convert data to natural language summary."""
        try:
            if not data:
                return f"No {entity_type} data available."
            
            count = len(data)
            summary = f"Found {count} {entity_type} record(s).\n\n"
            
            # Add key statistics if applicable
            if entity_type == "orders":
                total_amount = sum(item.get("total_amount", 0) for item in data)
                summary += f"Total order value: ${total_amount:,.2f}\n"
            
            elif entity_type == "products":
                total_inventory = sum(item.get("quantity_in_stock", 0) for item in data)
                summary += f"Total inventory quantity: {total_inventory:,}\n"
            
            elif entity_type == "employees":
                summary += f"Total employees: {count}\n"
            
            # Add sample records
            summary += "\nSample records:\n"
            for i, record in enumerate(data[:5], 1):
                summary += f"\n{i}. {json.dumps(record, default=str)}\n"
            
            if count > 5:
                summary += f"\n... and {count - 5} more records."
            
            return summary
        except Exception as e:
            logger.error(f"Error creating summary: {e}")
            return f"Error summarizing {entity_type} data."
    
    @staticmethod
    def filter_by_date_range(data: List[Dict], date_field: str, 
                            start_date: Optional[datetime] = None,
                            end_date: Optional[datetime] = None) -> List[Dict]:
        """Filter data by date range."""
        if not start_date and not end_date:
            return data
        
        filtered = []
        for record in data:
            if date_field not in record:
                continue
            
            record_date = record[date_field]
            if isinstance(record_date, str):
                try:
                    record_date = datetime.fromisoformat(record_date.replace("Z", "+00:00"))
                except:
                    continue
            
            if start_date and record_date < start_date:
                continue
            if end_date and record_date > end_date:
                continue
            
            filtered.append(record)
        
        return filtered
    
    @staticmethod
    def aggregate_by_field(data: List[Dict], group_by: str, 
                           aggregate_field: Optional[str] = None,
                           operation: str = "sum") -> Dict[str, Any]:
        """Aggregate data by a field."""
        if not data:
            return {}
        
        df = pd.DataFrame(data)
        
        if group_by not in df.columns:
            return {}
        
        if aggregate_field and aggregate_field in df.columns:
            if operation == "sum":
                result = df.groupby(group_by)[aggregate_field].sum().to_dict()
            elif operation == "avg":
                result = df.groupby(group_by)[aggregate_field].mean().to_dict()
            elif operation == "count":
                result = df.groupby(group_by)[aggregate_field].count().to_dict()
            else:
                result = df.groupby(group_by)[aggregate_field].sum().to_dict()
        else:
            result = df.groupby(group_by).size().to_dict()
        
        return result
    
    @staticmethod
    def format_for_llm(data: Any, format_type: str = "json") -> str:
        """
        Format data for LLM consumption.
        format_type: json, csv, markdown, summary
        """
        if isinstance(data, str):
            return data
        
        if not isinstance(data, list):
            data = [data] if data else []
        
        if format_type == "json":
            return DataTransformer.to_json(data)
        elif format_type == "csv":
            return DataTransformer.to_csv(data)
        elif format_type == "markdown":
            return DataTransformer.to_markdown_table(data)
        elif format_type == "summary":
            return DataTransformer.to_natural_language_summary(data, "records")
        else:
            return DataTransformer.to_json(data)
