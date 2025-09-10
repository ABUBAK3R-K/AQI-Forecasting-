#!/usr/bin/env python3
"""
Test script for external data sources integration.
"""

import os
import sys
import pandas as pd
from datetime import datetime

# Add the app directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

from app.data_fetcher import DataFetcher, fetch_and_save_data
from app.config import Config
from app.ml_model import _load_local_csv, predict_aqi

def test_data_sources():
    """Test external data sources"""
    print("🧪 Testing External Data Sources")
    print("=" * 50)
    
    config = Config()
    fetcher = DataFetcher(config)
    
    # Test 1: OpenAQ API
    print("1. Testing OpenAQ API...")
    aqi_data = fetcher.fetch_openaq_data()
    if aqi_data is not None:
        print(f"   ✅ OpenAQ: {len(aqi_data)} records fetched")
        print(f"   📊 Sample data: AQI range {aqi_data['aqi'].min():.1f} - {aqi_data['aqi'].max():.1f}")
    else:
        print("   ❌ OpenAQ: Failed to fetch data")
    
    # Test 2: Weather API
    print("\n2. Testing Weather API...")
    weather_data = fetcher.fetch_weather_data()
    if weather_data is not None:
        print(f"   ✅ Weather: Data fetched for {weather_data['city']}")
        print(f"   🌡️  Temperature: {weather_data['temperature']}°C")
        print(f"   💧 Humidity: {weather_data['humidity']}%")
    else:
        print("   ❌ Weather: Failed to fetch data (API key not configured)")
    
    # Test 3: Combined data
    print("\n3. Testing Combined Data...")
    combined_data = fetcher.fetch_combined_data()
    if combined_data is not None:
        print(f"   ✅ Combined: {len(combined_data)} records")
        print(f"   📋 Columns: {list(combined_data.columns)}")
    else:
        print("   ❌ Combined: Failed to fetch data")
    
    # Test 4: Save to CSV
    print("\n4. Testing Data Save...")
    if combined_data is not None:
        success = fetcher.save_data_to_csv(combined_data)
        if success:
            print("   ✅ Data saved to CSV successfully")
        else:
            print("   ❌ Failed to save data to CSV")
    
    print("\n" + "=" * 50)

def test_ml_integration():
    """Test ML model integration with external data"""
    print("🤖 Testing ML Model Integration")
    print("=" * 50)
    
    # Test data loading
    print("1. Testing Data Loading...")
    df = _load_local_csv()
    if df is not None:
        print(f"   ✅ Data loaded: {len(df)} records")
        print(f"   📊 Data range: {df['timestamp'].min()} to {df['timestamp'].max()}")
    else:
        print("   ❌ Failed to load data")
        return
    
    # Test AQI prediction
    print("\n2. Testing AQI Prediction...")
    try:
        aqi_24h = predict_aqi(24)
        aqi_48h = predict_aqi(48)
        print(f"   ✅ 24h AQI prediction: {aqi_24h:.1f}")
        print(f"   ✅ 48h AQI prediction: {aqi_48h:.1f}")
    except Exception as e:
        print(f"   ❌ Prediction failed: {e}")

def test_data_fetch_workflow():
    """Test the complete data fetch workflow"""
    print("🔄 Testing Complete Data Fetch Workflow")
    print("=" * 50)
    
    print("1. Fetching and saving data...")
    success = fetch_and_save_data()
    
    if success:
        print("   ✅ Data fetch workflow completed successfully")
        
        # Check if data was saved
        data_file = os.path.join("data", "aqi_history.csv")
        if os.path.exists(data_file):
            df = pd.read_csv(data_file)
            print(f"   📁 Data file created: {len(df)} records")
            print(f"   📊 Latest AQI: {df['aqi'].iloc[-1]:.1f}")
        else:
            print("   ⚠️  Data file not found")
    else:
        print("   ❌ Data fetch workflow failed")

def main():
    """Main test function"""
    print("🚀 External Data Sources Integration Test")
    print("=" * 60)
    
    # Test individual components
    test_data_sources()
    print()
    
    # Test ML integration
    test_ml_integration()
    print()
    
    # Test complete workflow
    test_data_fetch_workflow()
    
    print("\n" + "=" * 60)
    print("🎉 Testing completed!")
    print("\n📋 Next steps:")
    print("1. Get OpenWeatherMap API key from: https://openweathermap.org/api")
    print("2. Set OPENWEATHER_API_KEY environment variable")
    print("3. Configure your city and country in environment variables")
    print("4. Run the application to see real-time data integration")

if __name__ == "__main__":
    main()
