"""
Create sample ERP data for testing.
"""
from datetime import datetime, timedelta
from random import randint, choice, uniform
from app.models.erp_models import (
    Department, Employee, Product, Order, OrderItem,
    FinancialTransaction, InventoryLog
)


def create_sample_data(db):
    """Create sample ERP data."""
    
    # Departments
    departments_data = [
        {"name": "Sales", "code": "SALES", "budget": 500000},
        {"name": "Marketing", "code": "MKTG", "budget": 300000},
        {"name": "Operations", "code": "OPS", "budget": 400000},
        {"name": "Finance", "code": "FIN", "budget": 200000},
        {"name": "HR", "code": "HR", "budget": 150000},
    ]
    
    departments = []
    for dept_data in departments_data:
        dept = Department(**dept_data)
        db.add(dept)
        departments.append(dept)
    db.commit()
    
    # Employees
    first_names = ["John", "Jane", "Bob", "Alice", "Charlie", "Diana", "Eve", "Frank"]
    last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis"]
    positions = ["Manager", "Analyst", "Specialist", "Coordinator", "Director"]
    
    employees = []
    for i in range(20):
        dept = choice(departments)
        employee = Employee(
            first_name=choice(first_names),
            last_name=choice(last_names),
            email=f"employee{i}@company.com",
            phone=f"555-{randint(100, 999)}-{randint(1000, 9999)}",
            ssn=f"{randint(100, 999)}-{randint(10, 99)}-{randint(1000, 9999)}",
            department_id=dept.id,
            position=choice(positions),
            salary=uniform(40000, 120000),
            hire_date=datetime.now() - timedelta(days=randint(30, 1000))
        )
        db.add(employee)
        employees.append(employee)
    db.commit()
    
    # Products
    products_data = [
        {"name": "Laptop Pro", "sku": "LAP-001", "category": "Electronics", "price": 1299.99, "cost": 800, "quantity_in_stock": 50, "reorder_level": 20},
        {"name": "Wireless Mouse", "sku": "MOU-001", "category": "Accessories", "price": 29.99, "cost": 15, "quantity_in_stock": 200, "reorder_level": 50},
        {"name": "Mechanical Keyboard", "sku": "KEY-001", "category": "Accessories", "price": 149.99, "cost": 80, "quantity_in_stock": 75, "reorder_level": 30},
        {"name": "Monitor 27\"", "sku": "MON-001", "category": "Electronics", "price": 399.99, "cost": 250, "quantity_in_stock": 30, "reorder_level": 15},
        {"name": "USB-C Cable", "sku": "CAB-001", "category": "Accessories", "price": 19.99, "cost": 8, "quantity_in_stock": 500, "reorder_level": 100},
        {"name": "Webcam HD", "sku": "CAM-001", "category": "Electronics", "price": 79.99, "cost": 40, "quantity_in_stock": 5, "reorder_level": 10},
        {"name": "Desk Chair", "sku": "CHR-001", "category": "Furniture", "price": 299.99, "cost": 150, "quantity_in_stock": 25, "reorder_level": 10},
        {"name": "Standing Desk", "sku": "DSK-001", "category": "Furniture", "price": 599.99, "cost": 350, "quantity_in_stock": 12, "reorder_level": 5},
    ]
    
    products = []
    for prod_data in products_data:
        product = Product(**prod_data)
        db.add(product)
        products.append(product)
    db.commit()
    
    # Orders
    customers = ["Acme Corp", "Tech Solutions", "Global Industries", "Startup Inc", "Enterprise Ltd"]
    statuses = ["pending", "processing", "shipped", "delivered", "cancelled"]
    
    orders = []
    for i in range(50):
        order_date = datetime.now() - timedelta(days=randint(1, 90))
        expected_delivery = order_date + timedelta(days=randint(3, 10))
        is_delayed = 1 if randint(1, 10) <= 2 else 0  # 20% delayed
        actual_delivery = expected_delivery + timedelta(days=randint(-2, 5)) if is_delayed else expected_delivery
        
        order_status = choice(statuses)
        order = Order(
            order_number=f"ORD-{1000 + i}",
            customer_name=choice(customers),
            customer_email=f"customer{i}@example.com",
            customer_phone=f"555-{randint(100, 999)}-{randint(1000, 9999)}",
            department_id=choice(departments).id,
            status=order_status,
            total_amount=0,  # Will be calculated
            order_date=order_date,
            expected_delivery_date=expected_delivery,
            actual_delivery_date=actual_delivery if order_status in ["delivered", "shipped"] else None,
            is_delayed=is_delayed
        )
        db.add(order)
        orders.append(order)
    db.commit()
    
    # Order Items
    for order in orders:
        num_items = randint(1, 4)
        order_total = 0
        
        for _ in range(num_items):
            product = choice(products)
            quantity = randint(1, 5)
            unit_price = product.price
            subtotal = quantity * unit_price
            order_total += subtotal
            
            order_item = OrderItem(
                order_id=order.id,
                product_id=product.id,
                quantity=quantity,
                unit_price=unit_price,
                subtotal=subtotal
            )
            db.add(order_item)
        
        order.total_amount = order_total
    db.commit()
    
    # Financial Transactions
    transaction_types = ["revenue", "expense", "payment"]
    for i in range(100):
        transaction = FinancialTransaction(
            transaction_type=choice(transaction_types),
            description=f"Transaction {i+1}",
            amount=uniform(100, 10000),
            department_id=choice(departments).id if randint(1, 2) == 1 else None,
            order_id=choice(orders).id if choice(transaction_types) == "revenue" else None,
            transaction_date=datetime.now() - timedelta(days=randint(1, 90))
        )
        db.add(transaction)
    db.commit()
    
    # Inventory Logs
    log_types = ["restock", "sale", "return", "adjustment", "issue"]
    for i in range(150):
        product = choice(products)
        change_type = choice(log_types)
        quantity_change = randint(-10, 20) if change_type != "restock" else randint(10, 50)
        previous_quantity = product.quantity_in_stock
        new_quantity = max(0, previous_quantity + quantity_change)
        
        log = InventoryLog(
            product_id=product.id,
            change_type=change_type,
            quantity_change=quantity_change,
            previous_quantity=previous_quantity,
            new_quantity=new_quantity,
            reason=f"{change_type} - Log entry {i+1}",
            logged_at=datetime.now() - timedelta(days=randint(1, 60))
        )
        db.add(log)
    db.commit()
    
    # Count transactions and logs
    transaction_count = db.query(FinancialTransaction).count()
    log_count = db.query(InventoryLog).count()
    
    print(f"Created sample data:")
    print(f"  - {len(departments)} departments")
    print(f"  - {len(employees)} employees")
    print(f"  - {len(products)} products")
    print(f"  - {len(orders)} orders")
    print(f"  - {transaction_count} financial transactions")
    print(f"  - {log_count} inventory logs")
