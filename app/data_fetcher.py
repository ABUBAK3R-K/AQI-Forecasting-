"""
Data fetcher module for external air quality and weather data sources.
Integrates with OpenAQ API and OpenWeatherMap API.
"""

import os
import time
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Tuple
import requests
import pandas as pd
import numpy as np

from .config import Config
from .openaq_client import OpenAQClient

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")


class DataFetcher:
    """Fetches air quality and weather data from external APIs."""
    
    def __init__(self, config: Config = None):
        self.config = config or Config()
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'AQI-Forecasting-System/1.0'
        })
        self.openaq_client = OpenAQClient(config)
    
    def fetch_openaq_data(self, city: str = None, country: str = None, limit: int = 100) -> Optional[pd.DataFrame]:
        """
        Fetch air quality data from OpenAQ API using the official SDK.
        
        Args:
            city: City name (default from config)
            country: Country code (default from config)
            limit: Number of records to fetch
            
        Returns:
            DataFrame with air quality data or None if failed
        """
        city = city or self.config.OPENAQ_CITY
        country = country or self.config.OPENAQ_COUNTRY
        
        try:
            logger.info(f"Fetching OpenAQ data for {city}, {country}")
            
            # Use the OpenAQ SDK client
            if self.openaq_client and self.openaq_client.client:
                # Try to get measurements using the SDK
                df = self.openaq_client.get_measurements(
                    city=city, 
                    country=country, 
                    limit=limit,
                    hours_back=24
                )
                
                if df is not None and len(df) > 0:
                    logger.info(f"Successfully fetched {len(df)} OpenAQ records using SDK")
                    return df
                else:
                    logger.warning("No data returned from OpenAQ SDK")
            
            # Fallback to direct API call if SDK fails
            logger.info("Falling back to direct API call...")
            return self._fetch_openaq_direct_api(city, country, limit)
            
        except Exception as e:
            logger.error(f"Error fetching OpenAQ data: {e}")
            return None
    
    def _fetch_openaq_direct_api(self, city: str, country: str, limit: int) -> Optional[pd.DataFrame]:
        """
        Fallback method to fetch OpenAQ data using direct API calls.
        """
        try:
            # Try different OpenAQ API endpoints
            endpoints = [
                f"{self.config.OPENAQ_API_BASE}/measurements",
                "https://api.openaq.org/v2/measurements",
                "https://api.openaq.org/v1/measurements"
            ]
            
            for endpoint in endpoints:
                try:
                    params = {
                        'city': city,
                        'country': country,
                        'limit': limit,
                        'order_by': 'datetime',
                        'sort': 'desc'
                    }
                    
                    response = self.session.get(endpoint, params=params, timeout=self.config.REQUEST_TIMEOUT)
                    if response.status_code == 200:
                        data = response.json()
                        
                        if data.get('results'):
                            records = []
                            for result in data['results']:
                                value = result.get('value', 0)
                                parameter = result.get('parameter', '')
                                
                                if value > 0 and parameter in ['pm25', 'pm10']:
                                    aqi = self._convert_to_aqi(value, parameter)
                                    records.append({
                                        'timestamp': pd.to_datetime(result['date']['utc']),
                                        'aqi': aqi,
                                        'parameter': parameter,
                                        'value': value,
                                        'location': result.get('location'),
                                        'city': result.get('city'),
                                        'country': result.get('country')
                                    })
                            
                            if records:
                                df = pd.DataFrame(records)
                                df = df.sort_values('timestamp').reset_index(drop=True)
                                logger.info(f"Successfully fetched {len(df)} records from {endpoint}")
                                return df
                    
                except Exception as e:
                    logger.warning(f"Failed to fetch from {endpoint}: {e}")
                    continue
            
            logger.warning("All OpenAQ API endpoints failed")
            return None
            
        except Exception as e:
            logger.error(f"Error in direct API fallback: {e}")
            return None
    
    def fetch_weather_data(self, city: str = None, country_code: str = None) -> Optional[Dict]:
        """
        Fetch weather data from OpenWeatherMap API.
        
        Args:
            city: City name (default from config)
            country_code: Country code (default from config)
            
        Returns:
            Dictionary with weather data or None if failed
        """
        if not self.config.OPENWEATHER_API_KEY:
            logger.warning("OpenWeatherMap API key not configured")
            return None
        
        city = city or self.config.WEATHER_CITY
        country_code = country_code or self.config.WEATHER_COUNTRY_CODE
        
        try:
            # OpenWeatherMap API endpoint
            url = f"{self.config.OPENWEATHER_API_BASE}/weather"
            params = {
                'q': f"{city},{country_code}",
                'appid': self.config.OPENWEATHER_API_KEY,
                'units': 'metric'
            }
            
            logger.info(f"Fetching weather data for {city}, {country_code}")
            response = self.session.get(url, params=params, timeout=self.config.REQUEST_TIMEOUT)
            response.raise_for_status()
            
            data = response.json()
            
            weather_data = {
                'timestamp': datetime.utcnow(),
                'temperature': data['main']['temp'],
                'humidity': data['main']['humidity'],
                'pressure': data['main']['pressure'],
                'wind_speed': data['wind']['speed'],
                'wind_direction': data['wind'].get('deg', 0),
                'description': data['weather'][0]['description'],
                'city': data['name'],
                'country': data['sys']['country']
            }
            
            logger.info(f"Successfully fetched weather data for {city}")
            return weather_data
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching weather data: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error fetching weather data: {e}")
            return None
    
    def fetch_combined_data(self, city: str = None, country: str = None) -> Optional[pd.DataFrame]:
        """
        Fetch and combine air quality and weather data.
        
        Args:
            city: City name
            country: Country code
            
        Returns:
            Combined DataFrame or None if failed
        """
        # Fetch air quality data
        aqi_df = self.fetch_openaq_data(city, country)
        
        # Fetch weather data
        weather_data = self.fetch_weather_data(city, country)
        
        # If both fail, try alternative data sources
        if aqi_df is None and weather_data is None:
            logger.warning("Primary data sources failed, trying alternative sources...")
            aqi_df = self._fetch_alternative_aqi_data(city, country)
            weather_data = self._fetch_alternative_weather_data(city, country)
        
        if aqi_df is None and weather_data is None:
            logger.error("Failed to fetch data from all sources")
            return None
        
        # If we have both, combine them
        if aqi_df is not None and weather_data is not None:
            # Add weather data to each AQI record
            for col in ['temperature', 'humidity', 'pressure', 'wind_speed']:
                aqi_df[col] = weather_data[col]
            
            logger.info("Successfully combined air quality and weather data")
            return aqi_df
        
        # If we only have weather data, create a single record
        elif weather_data is not None:
            # Use default AQI value
            weather_data['aqi'] = 75.0  # Default moderate AQI
            df = pd.DataFrame([weather_data])
            logger.info("Using weather data with default AQI")
            return df
        
        # If we only have AQI data, use default weather values
        elif aqi_df is not None:
            aqi_df['temperature'] = 25.0
            aqi_df['humidity'] = 55.0
            aqi_df['pressure'] = 1013.0
            aqi_df['wind_speed'] = 2.0
            logger.info("Using AQI data with default weather values")
            return aqi_df
        
        return None
    
    def save_data_to_csv(self, df: pd.DataFrame, filename: str = "aqi_history.csv") -> bool:
        """
        Save DataFrame to CSV file in the data directory.
        
        Args:
            df: DataFrame to save
            filename: CSV filename
            
        Returns:
            True if successful, False otherwise
        """
        try:
            os.makedirs(DATA_DIR, exist_ok=True)
            filepath = os.path.join(DATA_DIR, filename)
            
            # If file exists, append new data
            if os.path.exists(filepath):
                existing_df = pd.read_csv(filepath)
                existing_df['timestamp'] = pd.to_datetime(existing_df['timestamp'])
                
                # Combine and remove duplicates
                combined_df = pd.concat([existing_df, df], ignore_index=True)
                combined_df = combined_df.drop_duplicates(subset=['timestamp'], keep='last')
                combined_df = combined_df.sort_values('timestamp').reset_index(drop=True)
                
                combined_df.to_csv(filepath, index=False)
                logger.info(f"Appended data to {filepath}")
            else:
                df.to_csv(filepath, index=False)
                logger.info(f"Created new data file: {filepath}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error saving data to CSV: {e}")
            return False
    
    def _convert_to_aqi(self, concentration: float, parameter: str) -> float:
        """
        Convert pollutant concentration to AQI.
        
        Args:
            concentration: Pollutant concentration
            parameter: Parameter type (pm25, pm10, etc.)
            
        Returns:
            AQI value
        """
        # Simplified AQI calculation
        # In a real implementation, you'd use the official AQI breakpoints
        
        if parameter == 'pm25':
            # PM2.5 AQI breakpoints (μg/m³)
            if concentration <= 12:
                return (concentration / 12) * 50
            elif concentration <= 35.4:
                return 51 + ((concentration - 12.1) / (35.4 - 12.1)) * 49
            elif concentration <= 55.4:
                return 101 + ((concentration - 35.5) / (55.4 - 35.5)) * 49
            elif concentration <= 150.4:
                return 151 + ((concentration - 55.5) / (150.4 - 55.5)) * 49
            elif concentration <= 250.4:
                return 201 + ((concentration - 150.5) / (250.4 - 150.5)) * 49
            else:
                return 301 + ((concentration - 250.5) / (500.4 - 250.5)) * 99
        
        elif parameter == 'pm10':
            # PM10 AQI breakpoints (μg/m³)
            if concentration <= 54:
                return (concentration / 54) * 50
            elif concentration <= 154:
                return 51 + ((concentration - 55) / (154 - 55)) * 49
            elif concentration <= 254:
                return 101 + ((concentration - 155) / (254 - 155)) * 49
            elif concentration <= 354:
                return 151 + ((concentration - 255) / (354 - 255)) * 49
            elif concentration <= 424:
                return 201 + ((concentration - 355) / (424 - 355)) * 49
            else:
                return 301 + ((concentration - 425) / (604 - 425)) * 99
        
        # Default fallback
        return min(concentration * 2, 500)
    
    def _fetch_alternative_aqi_data(self, city: str = None, country: str = None) -> Optional[pd.DataFrame]:
        """
        Fetch AQI data from alternative sources when primary sources fail.
        
        Args:
            city: City name
            country: Country code
            
        Returns:
            DataFrame with AQI data or None if failed
        """
        try:
            # Try a different OpenAQ endpoint or alternative API
            logger.info("Trying alternative AQI data source...")
            
            # For now, return None to fall back to synthetic data
            # In a real implementation, you could try:
            # - Different OpenAQ endpoints
            # - Other air quality APIs
            # - Scraping government websites
            # - Using cached data
            
            return None
            
        except Exception as e:
            logger.error(f"Error fetching alternative AQI data: {e}")
            return None
    
    def _fetch_alternative_weather_data(self, city: str = None, country: str = None) -> Optional[Dict]:
        """
        Fetch weather data from alternative sources when primary sources fail.
        
        Args:
            city: City name
            country: Country code
            
        Returns:
            Dictionary with weather data or None if failed
        """
        try:
            # Try alternative weather APIs or return default values
            logger.info("Trying alternative weather data source...")
            
            # Return default weather data as fallback
            return {
                'timestamp': datetime.utcnow(),
                'temperature': 25.0,
                'humidity': 55.0,
                'pressure': 1013.0,
                'wind_speed': 2.0,
                'wind_direction': 0,
                'description': 'Unknown',
                'city': city or 'Unknown',
                'country': country or 'Unknown'
            }
            
        except Exception as e:
            logger.error(f"Error fetching alternative weather data: {e}")
            return None


def fetch_and_save_data(config: Config = None) -> bool:
    """
    Fetch data from external sources and save to CSV.
    
    Args:
        config: Configuration object
        
    Returns:
        True if successful, False otherwise
    """
    config = config or Config()
    fetcher = DataFetcher(config)
    
    logger.info("Starting data fetch from external sources...")
    
    # Fetch combined data
    df = fetcher.fetch_combined_data()
    
    if df is None:
        logger.error("Failed to fetch data from external sources")
        return False
    
    # Save to CSV
    success = fetcher.save_data_to_csv(df)
    
    if success:
        logger.info(f"Successfully fetched and saved {len(df)} records")
    else:
        logger.error("Failed to save data to CSV")
    
    return success


if __name__ == "__main__":
    # Test the data fetcher
    success = fetch_and_save_data()
    if success:
        print("✅ Data fetch successful!")
    else:
        print("❌ Data fetch failed!")
