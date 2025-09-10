

"""
OpenAQ API client using the official Python SDK.
"""

import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, List
import pandas as pd

try:
    from openaq import OpenAQ
except ImportError:
    OpenAQ = None

from .config import Config

logger = logging.getLogger(__name__)


class OpenAQClient:
    """OpenAQ API client using the official Python SDK."""
    
    def __init__(self, config: Config = None):
        self.config = config or Config()
        self.client = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize the OpenAQ client."""
        if OpenAQ is None:
            logger.warning("OpenAQ Python SDK not installed. Install with: pip install openaq")
            return
        
        try:
            if self.config.OPENAQ_API_KEY:
                self.client = OpenAQ(api_key=self.config.OPENAQ_API_KEY)
                logger.info("OpenAQ client initialized with API key")
            else:
                self.client = OpenAQ()
                logger.info("OpenAQ client initialized without API key (limited access)")
        except Exception as e:
            logger.error(f"Failed to initialize OpenAQ client: {e}")
            self.client = None
    
    def get_locations(self, city: str = None, country: str = None, limit: int = 10) -> Optional[List[Dict]]:
        """
        Get available locations for a city/country.
        
        Args:
            city: City name
            country: Country code
            limit: Maximum number of locations to return
            
        Returns:
            List of location dictionaries or None if failed
        """
        if not self.client:
            logger.error("OpenAQ client not initialized")
            return None
        
        try:
            city = city or self.config.OPENAQ_CITY
            country = country or self.config.OPENAQ_COUNTRY
            
            logger.info(f"Fetching locations for {city}, {country}")
            
            # Search for locations
            locations = self.client.locations.get(
                city=city,
                country=country,
                limit=limit
            )
            
            if locations and hasattr(locations, 'results'):
                location_list = []
                for location in locations.results:
                    location_list.append({
                        'id': location.id,
                        'name': location.name,
                        'city': location.city,
                        'country': location.country,
                        'coordinates': {
                            'latitude': location.coordinates.latitude,
                            'longitude': location.coordinates.longitude
                        },
                        'parameters': [param.parameter for param in location.parameters] if location.parameters else []
                    })
                
                logger.info(f"Found {len(location_list)} locations")
                return location_list
            else:
                logger.warning(f"No locations found for {city}, {country}")
                return []
                
        except Exception as e:
            logger.error(f"Error fetching locations: {e}")
            return None
    
    def get_measurements(self, location_id: str = None, city: str = None, country: str = None, 
                        limit: int = 100, hours_back: int = 24) -> Optional[pd.DataFrame]:
        """
        Get air quality measurements.
        
        Args:
            location_id: Specific location ID
            city: City name
            country: Country code
            limit: Maximum number of measurements
            hours_back: Hours of historical data to fetch
            
        Returns:
            DataFrame with measurements or None if failed
        """
        if not self.client:
            logger.error("OpenAQ client not initialized")
            return None
        
        try:
            # Calculate date range
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(hours=hours_back)
            
            logger.info(f"Fetching measurements from {start_date} to {end_date}")
            
            if location_id:
                # Fetch from specific location
                measurements = self.client.measurements.get(
                    location_id=location_id,
                    date_from=start_date.isoformat(),
                    date_to=end_date.isoformat(),
                    limit=limit
                )
            else:
                # Fetch from city/country
                city = city or self.config.OPENAQ_CITY
                country = country or self.config.OPENAQ_COUNTRY
                
                measurements = self.client.measurements.get(
                    city=city,
                    country=country,
                    date_from=start_date.isoformat(),
                    date_to=end_date.isoformat(),
                    limit=limit
                )
            
            if not measurements or not hasattr(measurements, 'results'):
                logger.warning("No measurements found")
                return None
            
            # Process measurements
            records = []
            for measurement in measurements.results:
                # Convert to AQI based on parameter
                aqi = self._convert_to_aqi(measurement.value, measurement.parameter)
                
                records.append({
                    'timestamp': pd.to_datetime(measurement.date.utc),
                    'aqi': aqi,
                    'parameter': measurement.parameter,
                    'value': measurement.value,
                    'unit': measurement.unit,
                    'location_id': measurement.location_id,
                    'location_name': measurement.location,
                    'city': measurement.city,
                    'country': measurement.country
                })
            
            if not records:
                logger.warning("No valid measurements found")
                return None
            
            df = pd.DataFrame(records)
            df = df.sort_values('timestamp').reset_index(drop=True)
            
            logger.info(f"Successfully fetched {len(df)} measurements")
            return df
            
        except Exception as e:
            logger.error(f"Error fetching measurements: {e}")
            return None
    
    def get_latest_measurements(self, location_id: str = None, city: str = None, country: str = None) -> Optional[pd.DataFrame]:
        """
        Get the latest measurements.
        
        Args:
            location_id: Specific location ID
            city: City name
            country: Country code
            
        Returns:
            DataFrame with latest measurements or None if failed
        """
        return self.get_measurements(location_id, city, country, limit=10, hours_back=1)
    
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
    
    def close(self):
        """Close the OpenAQ client."""
        if self.client:
            try:
                self.client.close()
                logger.info("OpenAQ client closed")
            except Exception as e:
                logger.error(f"Error closing OpenAQ client: {e}")


def test_openaq_client():
    """Test the OpenAQ client."""
    print("🧪 Testing OpenAQ Client")
    print("=" * 40)
    
    config = Config()
    client = OpenAQClient(config)
    
    if not client.client:
        print("❌ OpenAQ client not initialized")
        return False
    
    # Test 1: Get locations
    print("1. Testing location search...")
    locations = client.get_locations()
    if locations:
        print(f"   ✅ Found {len(locations)} locations")
        for loc in locations[:3]:  # Show first 3
            print(f"   📍 {loc['name']} ({loc['city']}, {loc['country']})")
    else:
        print("   ❌ No locations found")
    
    # Test 2: Get measurements
    print("\n2. Testing measurements...")
    measurements = client.get_latest_measurements()
    if measurements is not None:
        print(f"   ✅ Found {len(measurements)} measurements")
        if len(measurements) > 0:
            latest = measurements.iloc[-1]
            print(f"   📊 Latest AQI: {latest['aqi']:.1f} ({latest['parameter']})")
    else:
        print("   ❌ No measurements found")
    
    client.close()
    return True


if __name__ == "__main__":
    test_openaq_client()
