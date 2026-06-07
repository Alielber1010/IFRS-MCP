"""
ERP data models representing business entities.
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()


class Department(Base):
    """Department model."""
    __tablename__ = "departments"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    code = Column(String(20), unique=True, nullable=False)
    budget = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    employees = relationship("Employee", back_populates="department")
    orders = relationship("Order", back_populates="department")


class Employee(Base):
    """Employee model."""
    __tablename__ = "employees"
    
    id = Column(Integer, primary_key=True, index=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    phone = Column(String(20))
    ssn = Column(String(11))  # Will be masked in responses
    department_id = Column(Integer, ForeignKey("departments.id"))
    position = Column(String(100))
    salary = Column(Float)
    hire_date = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    department = relationship("Department", back_populates="employees")


class Product(Base):
    """Product/Inventory model."""
    __tablename__ = "products"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    sku = Column(String(50), unique=True, nullable=False)
    category = Column(String(100))
    price = Column(Float, nullable=False)
    cost = Column(Float)
    quantity_in_stock = Column(Integer, default=0)
    reorder_level = Column(Integer, default=10)
    supplier = Column(String(200))
    created_at = Column(DateTime, default=datetime.utcnow)
    
    order_items = relationship("OrderItem", back_populates="product")


class Order(Base):
    """Order model."""
    __tablename__ = "orders"
    
    id = Column(Integer, primary_key=True, index=True)
    order_number = Column(String(50), unique=True, nullable=False)
    customer_name = Column(String(200), nullable=False)
    customer_email = Column(String(255))
    customer_phone = Column(String(20))
    department_id = Column(Integer, ForeignKey("departments.id"))
    status = Column(String(50), default="pending")  # pending, processing, shipped, delivered, cancelled
    total_amount = Column(Float, nullable=False)
    order_date = Column(DateTime, default=datetime.utcnow)
    expected_delivery_date = Column(DateTime)
    actual_delivery_date = Column(DateTime)
    is_delayed = Column(Integer, default=0)  # 0 = on time, 1 = delayed
    created_at = Column(DateTime, default=datetime.utcnow)
    
    department = relationship("Department", back_populates="orders")
    items = relationship("OrderItem", back_populates="order")


class OrderItem(Base):
    """Order item model."""
    __tablename__ = "order_items"
    
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Float, nullable=False)
    subtotal = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    order = relationship("Order", back_populates="items")
    product = relationship("Product", back_populates="order_items")


class FinancialTransaction(Base):
    """Financial transaction model."""
    __tablename__ = "financial_transactions"
    
    id = Column(Integer, primary_key=True, index=True)
    transaction_type = Column(String(50), nullable=False)  # revenue, expense, payment
    description = Column(Text)
    amount = Column(Float, nullable=False)
    department_id = Column(Integer, ForeignKey("departments.id"))
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=True)
    transaction_date = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    department = relationship("Department")


class InventoryLog(Base):
    """Inventory change log."""
    __tablename__ = "inventory_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    change_type = Column(String(50), nullable=False)  # restock, sale, return, adjustment, issue
    quantity_change = Column(Integer, nullable=False)
    previous_quantity = Column(Integer, nullable=False)
    new_quantity = Column(Integer, nullable=False)
    reason = Column(Text)
    logged_at = Column(DateTime, default=datetime.utcnow)
    
    product = relationship("Product")
