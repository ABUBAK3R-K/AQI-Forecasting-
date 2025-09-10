import os


class Config:
    """Application configuration and defaults.

    Values can be overridden via environment variables.
    """

    # Flask
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key")

    # Database (SQLite file in project root by default)
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///aqi.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # AQI thresholds
    SAFE_AQI_THRESHOLD = int(os.environ.get("SAFE_AQI_THRESHOLD", "100"))

    # Model paths
    MODELS_DIR = os.environ.get("MODELS_DIR", os.path.join(os.path.dirname(os.path.dirname(__file__)), "models"))
    MODEL_FILENAME = os.environ.get("MODEL_FILENAME", "aqi_forecast_model.joblib")

    # OpenAQ / Data
    OPENAQ_API_KEY = os.environ.get("OPENAQ_API_KEY")  # OpenAQ API key
    OPENAQ_API_BASE = os.environ.get("OPENAQ_API_BASE", "https://api.openaq.org/v2")
    OPENAQ_CITY = os.environ.get("OPENAQ_CITY", "Delhi")  # Default city for AQI data
    OPENAQ_COUNTRY = os.environ.get("OPENAQ_COUNTRY", "IN")  # Default country
    OPENAQ_LOCATION_ID = os.environ.get("OPENAQ_LOCATION_ID")  # Specific location ID (optional)

    # Weather API (OpenWeatherMap)
    OPENWEATHER_API_KEY = os.environ.get("OPENWEATHER_API_KEY")
    OPENWEATHER_API_BASE = os.environ.get("OPENWEATHER_API_BASE", "https://api.openweathermap.org/data/2.5")
    WEATHER_CITY = os.environ.get("WEATHER_CITY", "Delhi")
    WEATHER_COUNTRY_CODE = os.environ.get("WEATHER_COUNTRY_CODE", "IN")

    # Data fetching settings
    DATA_FETCH_INTERVAL_HOURS = int(os.environ.get("DATA_FETCH_INTERVAL_HOURS", "1"))
    MAX_RETRIES = int(os.environ.get("MAX_RETRIES", "3"))
    REQUEST_TIMEOUT = int(os.environ.get("REQUEST_TIMEOUT", "30"))

    # Translation
    DEFAULT_LANGUAGE = os.environ.get("DEFAULT_LANGUAGE", "en")

    # Twilio WhatsApp (optional)
    TWILIO_ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID")
    TWILIO_AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN")
    TWILIO_WHATSAPP_FROM = os.environ.get("TWILIO_WHATSAPP_FROM")  # e.g., 'whatsapp:+14155238886'

    # Meta WhatsApp Cloud API (optional)
    META_WHATSAPP_PHONE_NUMBER_ID = os.environ.get("META_WHATSAPP_PHONE_NUMBER_ID")
    META_WHATSAPP_ACCESS_TOKEN = os.environ.get("META_WHATSAPP_ACCESS_TOKEN")


def ensure_directories(config: Config) -> None:
    """Ensure required directories exist (e.g., models directory)."""
    os.makedirs(config.MODELS_DIR, exist_ok=True)


