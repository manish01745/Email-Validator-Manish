"""
Database Initialization Script for Local Development
Ye script local SQLite database setup karega aur test user create karega
"""
from app import create_app, db
from app.models import User
from werkzeug.security import generate_password_hash
import os

def init_local_database():
    # Force development mode
    os.environ['FLASK_ENV'] = 'development'
    
    app = create_app()
    
    with app.app_context():
        print("[*] Initializing local database...")
        
        # Drop all tables (fresh start)
        db.drop_all()
        print("[OK] Dropped existing tables")
        
        # Create all tables
        db.create_all()
        print("[OK] Created all tables")
        
        # Create test admin user
        admin = User(
            username='admin',
            email='admin@test.com',
            password=generate_password_hash('admin123'),
            is_admin=True,
            is_active=True
        )
        
        # Create test regular user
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
        
        print("[OK] Created test users:")
        print("   [Admin] username: admin, password: admin123")
        print("   [User]  username: test, password: test123")
        print("\n[SUCCESS] Database initialized successfully!")
        print(f"[INFO] Database location: {app.config['SQLALCHEMY_DATABASE_URI']}")

if __name__ == '__main__':
    init_local_database()
