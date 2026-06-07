"""
Permission management and role-based access control.
"""
from typing import List, Optional
from app.models.user_models import User
from enum import Enum


class Permission(Enum):
    """System permissions."""
    READ_ORDERS = "read:orders"
    READ_INVENTORY = "read:inventory"
    READ_FINANCE = "read:finance"
    READ_EMPLOYEES = "read:employees"
    READ_HR = "read:hr"
    QUERY_LLM = "query:llm"
    VIEW_AUDIT_LOG = "view:audit_log"
    ADMIN = "admin"


class Role:
    """Role definitions with associated permissions."""
    
    ROLES = {
        "user": [
            Permission.READ_ORDERS,
            Permission.READ_INVENTORY,
            Permission.QUERY_LLM
        ],
        "analyst": [
            Permission.READ_ORDERS,
            Permission.READ_INVENTORY,
            Permission.READ_FINANCE,
            Permission.QUERY_LLM
        ],
        "admin": [
            Permission.READ_ORDERS,
            Permission.READ_INVENTORY,
            Permission.READ_FINANCE,
            Permission.READ_EMPLOYEES,
            Permission.READ_HR,
            Permission.QUERY_LLM,
            Permission.VIEW_AUDIT_LOG,
            Permission.ADMIN
        ]
    }
    
    @staticmethod
    def get_permissions(role: str) -> List[Permission]:
        """Get permissions for a role."""
        return Role.ROLES.get(role, [])
    
    @staticmethod
    def has_permission(user: User, permission: Permission) -> bool:
        """Check if user has a specific permission."""
        if user.is_admin:
            return True
        
        user_permissions = Role.get_permissions(user.role)
        return permission in user_permissions
    
    @staticmethod
    def can_access_entity(user: User, entity_type: str) -> bool:
        """Check if user can access a specific entity type."""
        entity_permissions = {
            "orders": Permission.READ_ORDERS,
            "products": Permission.READ_INVENTORY,
            "financial_transactions": Permission.READ_FINANCE,
            "employees": Permission.READ_EMPLOYEES
        }
        
        permission = entity_permissions.get(entity_type)
        if not permission:
            return True  # Allow access to unknown entities
        
        return Role.has_permission(user, permission)
