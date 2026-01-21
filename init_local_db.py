"""
Database Initialization Script
This script initializes the MySQL database and creates default users.

Usage:
    python init_local_db.py

Requirements:
    - MySQL server must be running
    - Database 'email_validation' must exist
    - Credentials in config.py must be correct

WARNING: This script will DROP all existing tables and recreate them.
         All data will be lost!
"""
from app import create_app, db
from app.models import User
from werkzeug.security import generate_password_hash
import os
import sys

def init_local_database():
    """Initialize database with tables and default users"""
    try:
        # Force development mode
        os.environ['FLASK_ENV'] = 'development'
        
        app = create_app()
        
        with app.app_context():
            print("[*] Initializing database...")
            print(f"[*] Database: {app.config['SQLALCHEMY_DATABASE_URI']}")
            
            # Drop all tables (fresh start)
            print("[*] Dropping existing tables...")
            db.drop_all()
            print("[✓] Dropped existing tables")
            
            # Create all tables
            print("[*] Creating tables...")
            db.create_all()
            print("[✓] Created all tables")
            
            # Create default admin user
            admin = User(
                username='admin',
                email='admin@test.com',
                password=generate_password_hash('admin123'),
                is_admin=True,
                is_active=True
            )
            
            # Create default regular user
            user = User(
                username='test',
                email='test@test.com',
                password=generate_password_hash('test123'),
                is_admin=False,
                is_active=True
            )
            
            db.session.add(admin)
            db.session.add(user)
            db.session.commit()
            
            print("\n[✓] Database initialized successfully!")
            print("\n[INFO] Default users created:")
            print("   Admin User:")
            print("     Username: admin")
            print("     Password: admin123")
            print("     Email: admin@test.com")
            print("\n   Regular User:")
            print("     Username: test")
            print("     Password: test123")
            print("     Email: test@test.com")
            print("\n[WARNING] Please change default passwords after first login!")
            
    except Exception as e:
        print(f"\n[ERROR] Database initialization failed!")
        print(f"[ERROR] {str(e)}")
        print("\nTroubleshooting:")
        print("1. Ensure MySQL server is running")
        print("2. Create database: CREATE DATABASE email_validation;")
        print("3. Check credentials in config.py")
        print("4. Install dependencies: pip install -r requirements.txt")
        sys.exit(1)

if __name__ == '__main__':
    print("=" * 60)
    print("Email Validator - Database Initialization")
    print("=" * 60)
    print("\nWARNING: This will delete all existing data!")
    
    # Ask for confirmation
    response = input("\nContinue? (yes/no): ").strip().lower()
    
    if response in ['yes', 'y']:
        init_local_database()
    else:
        print("\n[INFO] Database initialization cancelled.")
        sys.exit(0)
