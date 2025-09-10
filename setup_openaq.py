#!/usr/bin/env python3
"""
Setup script for OpenAQ API key configuration.
"""

import os
import sys

def setup_openaq():
    """Setup OpenAQ API key."""
    print("🌐 OpenAQ API Setup")
    print("=" * 40)
    
    print("\n📋 Steps to get your OpenAQ API key:")
    print("1. Visit: https://explore.openaq.org/register")
    print("2. Create a free account")
    print("3. Get your API key from the dashboard")
    print("4. Enter it below")
    
    api_key = input("\n🔑 Enter your OpenAQ API key (or press Enter to skip): ").strip()
    
    if api_key:
        # Set environment variable
        os.environ['OPENAQ_API_KEY'] = api_key
        print("✅ OpenAQ API key set for current session")
        
        # Test the API key
        print("\n🧪 Testing OpenAQ API key...")
        try:
            sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))
            from app.openaq_client import test_openaq_client
            
            if test_openaq_client():
                print("✅ OpenAQ API key is working!")
            else:
                print("❌ OpenAQ API key test failed")
        except Exception as e:
            print(f"❌ Error testing API key: {e}")
    else:
        print("⚠️  Skipping API key setup. The system will use limited access.")
    
    # Configure location
    print("\n📍 Location Configuration")
    city = input("Enter your city name (default: Delhi): ").strip() or "Delhi"
    country = input("Enter your country code (default: IN): ").strip() or "IN"
    
    os.environ['OPENAQ_CITY'] = city
    os.environ['OPENAQ_COUNTRY'] = country
    os.environ['WEATHER_CITY'] = city
    os.environ['WEATHER_COUNTRY_CODE'] = country
    
    print(f"✅ Location set to: {city}, {country}")
    
    # Test data fetching
    print("\n🔄 Testing data fetching...")
    try:
        from app.data_fetcher import fetch_and_save_data
        
        success = fetch_and_save_data()
        if success:
            print("✅ Data fetching test successful!")
        else:
            print("⚠️  Data fetching test failed, but system will use fallback data")
    except Exception as e:
        print(f"❌ Error testing data fetching: {e}")
    
    print("\n🎉 Setup completed!")
    print("\n📋 Next steps:")
    print("1. Run: python run.py")
    print("2. Open: http://127.0.0.1:8000")
    print("3. The system will automatically fetch data every hour")

if __name__ == "__main__":
    setup_openaq()
