"""Database initialization script."""

import os
from dotenv import load_dotenv
from database import init_db, SessionLocal, User
from database.models import UserRole

# Load environment variables
load_dotenv()


def create_admin_user():
    """Create default admin user if it doesn't exist."""
    db = SessionLocal()
    try:
        # Check if admin user already exists
        admin_email = os.getenv("ADMIN_EMAIL", "admin@example.com")
        existing_admin = db.query(User).filter(User.email == admin_email).first()
        
        if existing_admin:
            print(f"Admin user '{admin_email}' already exists. Skipping creation.")
            return
        
        # Create admin user
        admin = User(
            email=admin_email,
            role=UserRole.admin
        )
        admin.set_password(os.getenv("ADMIN_PASSWORD", "admin123"))
        
        db.add(admin)
        db.commit()
        db.refresh(admin)
        
        print(f"✓ Admin user created successfully!")
        print(f"  Email: {admin.email}")
        print(f"  Role: {admin.role.value}")
        print(f"  ID: {admin.id}")
        
    except Exception as e:
        print(f"✗ Error creating admin user: {e}")
        db.rollback()
    finally:
        db.close()


def main():
    """Main function to initialize database and create admin user."""
    print("=" * 60)
    print("Database Initialization")
    print("=" * 60)
    
    try:
        # Initialize database (create tables)
        init_db()
        print("\n✓ Database tables created successfully!")
        
        # Create admin user
        print("\nCreating admin user...")
        create_admin_user()
        
        # Verify tables
        print("\n" + "=" * 60)
        print("Database initialization completed!")
        print("=" * 60)
        print("\nTables created:")
        print("  - users")
        print("  - predictions")
        print("\nYou can now:")
        print("  1. Connect to the database")
        print("  2. Use the admin credentials to authenticate")
        print("  3. Start creating predictions")
        
    except Exception as e:
        print(f"\n✗ Error during initialization: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
