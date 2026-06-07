"""
Initialize database with tables and sample data.
"""
from app.data_access.database import init_db, SessionLocal
from app.models.user_models import User
from app.security.auth import get_password_hash
from database.sample_data import create_sample_data

if __name__ == "__main__":
    print("Initializing database...")
    
    # Create tables
    init_db()
    print("[OK] Database tables created")
    
    # Create sample data
    db = SessionLocal()
    try:
        create_sample_data(db)
        print("[OK] Sample data created")
        
        # Create default admin user
        admin = db.query(User).filter(User.username == "admin").first()
        if not admin:
            admin = User(
                username="admin",
                email="admin@erp-llm.com",
                hashed_password=get_password_hash("admin123"),
                full_name="System Administrator",
                role="admin",
                is_admin=True,
                is_active=True
            )
            db.add(admin)
            db.commit()
            print("[OK] Default admin user created (username: admin, password: admin123)")
        
        # Create default test user
        test_user = db.query(User).filter(User.username == "user").first()
        if not test_user:
            test_user = User(
                username="user",
                email="user@erp-llm.com",
                hashed_password=get_password_hash("user123"),
                full_name="Test User",
                role="user",
                is_active=True
            )
            db.add(test_user)
            db.commit()
            print("[OK] Default test user created (username: user, password: user123)")
        
    except Exception as e:
        print(f"Error: {e}")
        db.rollback()
    finally:
        db.close()
    
    print("\nDatabase initialization complete!")
