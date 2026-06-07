"""
Configuration management for the ERP LLM system.
"""
from pydantic_settings import BaseSettings
from typing import List
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Application
    app_name: str = "ERP LLM System"
    app_version: str = "1.0.0"
    debug: bool = True
    
    # Database
    database_url: str = "sqlite:///./erp_data.db"
    
    # LLM
    openai_api_key: str = ""
    llm_model: str = "gpt-4"
    llm_temperature: float = 0.3
    use_local_llm: bool = False
    
    # ERP API
    erp_api_url: str = ""
    erp_api_key: str = ""
    erp_connection_type: str = "rest"  # rest, odata, sql
    
    # Security
    secret_key: str = "change-this-secret-key-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # Logging
    log_level: str = "INFO"
    log_file: str = "logs/erp_llm.log"
    enable_audit_log: bool = True
    
    # Data Masking
    mask_sensitive_data: bool = True
    masked_fields: str = "ssn,credit_card,email,phone"
    
    # Rate Limiting
    rate_limit_per_minute: int = 60
    
    @property
    def masked_fields_list(self) -> List[str]:
        """Convert comma-separated masked fields to list."""
        return [field.strip() for field in self.masked_fields.split(",")]
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()
