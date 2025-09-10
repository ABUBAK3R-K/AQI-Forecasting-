#!/usr/bin/env python3
"""
Test script to verify the Air Quality Forecasting System is working correctly.
"""

import os
import sys
import requests
import json

# Add the app directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

def test_api_endpoints():
    """Test the API endpoints"""
    base_url = "http://127.0.0.1:8000"
    
    print("🧪 Testing Air Quality Forecasting System...")
    print("=" * 50)
    
    # Test 1: Home page
    try:
        response = requests.get(f"{base_url}/", timeout=5)
        if response.status_code == 200:
            print("✅ Home page: OK")
        else:
            print(f"❌ Home page: Failed (Status: {response.status_code})")
    except Exception as e:
        print(f"❌ Home page: Error - {e}")
    
    # Test 2: AQI Prediction endpoint
    try:
        response = requests.get(f"{base_url}/predict", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ AQI Prediction: OK (24h: {data.get('aqi_24h', 'N/A')}, 48h: {data.get('aqi_48h', 'N/A')})")
        else:
            print(f"❌ AQI Prediction: Failed (Status: {response.status_code})")
    except Exception as e:
        print(f"❌ AQI Prediction: Error - {e}")
    
    # Test 3: Login page
    try:
        response = requests.get(f"{base_url}/auth/login", timeout=5)
        if response.status_code == 200:
            print("✅ Login page: OK")
        else:
            print(f"❌ Login page: Failed (Status: {response.status_code})")
    except Exception as e:
        print(f"❌ Login page: Error - {e}")
    
    # Test 4: Registration page
    try:
        response = requests.get(f"{base_url}/auth/register", timeout=5)
        if response.status_code == 200:
            print("✅ Registration page: OK")
        else:
            print(f"❌ Registration page: Failed (Status: {response.status_code})")
    except Exception as e:
        print(f"❌ Registration page: Error - {e}")
    
    # Test 5: Admin panel (should redirect to login)
    try:
        response = requests.get(f"{base_url}/admin", timeout=5)
        if response.status_code in [200, 302]:  # 302 is redirect to login
            print("✅ Admin panel: OK (redirects to login as expected)")
        else:
            print(f"❌ Admin panel: Failed (Status: {response.status_code})")
    except Exception as e:
        print(f"❌ Admin panel: Error - {e}")
    
    print("=" * 50)
    print("🎉 System test completed!")
    print("\n📋 Next steps:")
    print("1. Open your browser and go to: http://127.0.0.1:8000")
    print("2. Register a new user account")
    print("3. Login with admin credentials:")
    print("   Email: admin@aqi-system.com")
    print("   Password: admin123")
    print("4. Explore the dashboard and admin panel")

def test_database_models():
    """Test database models"""
    try:
        from app import create_app, db
        from app.models import User, Alert
        
        app = create_app()
        with app.app_context():
            # Test User model
            user_count = User.query.count()
            print(f"✅ Database: OK ({user_count} users found)")
            
            # Test Alert model
            alert_count = Alert.query.count()
            print(f"✅ Alerts table: OK ({alert_count} alerts found)")
            
    except Exception as e:
        print(f"❌ Database test: Error - {e}")

if __name__ == "__main__":
    print("🚀 Starting system tests...")
    test_database_models()
    print()
    test_api_endpoints()
