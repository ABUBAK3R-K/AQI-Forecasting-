#!/usr/bin/env python3
"""
Script to create an admin user for the Air Quality Forecasting System.
Run this script to set up the first admin user.
"""

import os
import sys
from werkzeug.security import generate_password_hash

# Add the app directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

from app import create_app, db
from app.models import User

def create_admin_user():
    """Create an admin user"""
    app = create_app()
    
    with app.app_context():
        # Check if admin user already exists
        existing_admin = User.query.filter_by(role='admin').first()
        if existing_admin:
            print(f"Admin user already exists: {existing_admin.email}")
            return
        
        # Create admin user
        admin = User(
            name="System Administrator",
            email="admin@aqi-system.com",
            phone="+1234567890",
            age=30,
            health_condition="",
            language="en",
            role="admin"
        )
        admin.set_password("admin123")  # Change this password!
        
        db.session.add(admin)
        db.session.commit()
        
        print("Admin user created successfully!")
        print("Email: admin@aqi-system.com")
        print("Password: admin123")
        print("\nIMPORTANT: Change the admin password after first login!")

if __name__ == "__main__":
    create_admin_user()
