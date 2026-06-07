"""
Data masking utilities for sensitive information.
"""
import re
from typing import Dict, List, Any, Optional
from app.config import settings
import logging

logger = logging.getLogger(__name__)


class DataMasker:
    """Masks sensitive data in ERP responses."""
    
    # Patterns for detecting sensitive data
    SSN_PATTERN = re.compile(r'\b\d{3}-\d{2}-\d{4}\b')
    EMAIL_PATTERN = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b')
    PHONE_PATTERN = re.compile(r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b')
    CREDIT_CARD_PATTERN = re.compile(r'\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b')
    
    @staticmethod
    def mask_ssn(value: str) -> str:
        """Mask Social Security Number."""
        if not value:
            return value
        return re.sub(DataMasker.SSN_PATTERN, "***-**-****", str(value))
    
    @staticmethod
    def mask_email(value: str) -> str:
        """Mask email address."""
        if not value:
            return value
        match = re.search(DataMasker.EMAIL_PATTERN, str(value))
        if match:
            email = match.group()
            parts = email.split("@")
            if len(parts) == 2:
                username = parts[0]
                domain = parts[1]
                masked_username = username[0] + "*" * (len(username) - 1) if len(username) > 1 else "*"
                return f"{masked_username}@{domain}"
        return value
    
    @staticmethod
    def mask_phone(value: str) -> str:
        """Mask phone number."""
        if not value:
            return value
        return re.sub(DataMasker.PHONE_PATTERN, "***-***-****", str(value))
    
    @staticmethod
    def mask_credit_card(value: str) -> str:
        """Mask credit card number."""
        if not value:
            return value
        return re.sub(DataMasker.CREDIT_CARD_PATTERN, "****-****-****-****", str(value))
    
    @staticmethod
    def mask_field_value(field_name: str, value: Any) -> Any:
        """Mask a field value based on field name."""
        if not settings.mask_sensitive_data:
            return value
        
        if value is None:
            return value
        
        field_lower = field_name.lower()
        value_str = str(value)
        
        # Check if field name indicates sensitive data
        if "ssn" in field_lower or "social" in field_lower:
            return DataMasker.mask_ssn(value_str)
        elif "email" in field_lower:
            return DataMasker.mask_email(value_str)
        elif "phone" in field_lower:
            return DataMasker.mask_phone(value_str)
        elif "credit" in field_lower or "card" in field_lower:
            return DataMasker.mask_credit_card(value_str)
        elif field_lower in settings.masked_fields_list:
            # Generic masking for configured fields
            if isinstance(value, str) and len(value) > 4:
                return value[0] + "*" * (len(value) - 2) + value[-1]
            return "***"
        
        return value
    
    @staticmethod
    def mask_record(record: Dict) -> Dict:
        """Mask sensitive fields in a record."""
        if not settings.mask_sensitive_data:
            return record
        
        masked = {}
        for key, value in record.items():
            masked[key] = DataMasker.mask_field_value(key, value)
        
        return masked
    
    @staticmethod
    def mask_data(data: List[Dict]) -> List[Dict]:
        """Mask sensitive data in a list of records."""
        if not settings.mask_sensitive_data:
            return data
        
        return [DataMasker.mask_record(record) for record in data]
    
    @staticmethod
    def mask_text(text: str) -> str:
        """Mask sensitive patterns in free text."""
        if not settings.mask_sensitive_data:
            return text
        
        text = DataMasker.mask_ssn(text)
        text = DataMasker.mask_email(text)
        text = DataMasker.mask_phone(text)
        text = DataMasker.mask_credit_card(text)
        
        return text
