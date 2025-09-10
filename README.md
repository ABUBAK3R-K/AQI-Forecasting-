# Air Quality Forecasting System

A comprehensive Flask-based web application that provides intelligent air quality predictions and personalized health recommendations with subscriber management.

## Features

### Core Functionality
- **24-48 Hour AQI Forecasts**: Machine learning-powered air quality predictions
- **Personalized Recommendations**: Health advice based on user profile (age, health conditions)
- **Multi-language Support**: Notifications in user's preferred language
- **WhatsApp Integration**: Automated alerts via Twilio or Meta WhatsApp API

### Web Application Features
- **User Registration & Authentication**: Secure user accounts with password hashing
- **User Dashboard**: Personalized AQI forecasts and health recommendations
- **Profile Management**: Update health conditions, language preferences, contact info
- **Admin Panel**: Manage subscribers, export data, trigger alerts
- **Responsive Design**: Modern UI with Bootstrap 5

## Project Structure

```
aqi-project/
├── app/
│   ├── __init__.py          # Flask app factory
│   ├── auth.py              # Authentication routes and forms
│   ├── config.py            # Configuration settings
│   ├── main.py              # Main application logic
│   ├── models.py            # Database models (User, Alert)
│   ├── ml_model.py          # Machine learning model
│   ├── notifier.py          # WhatsApp notification system
│   ├── routes.py            # Web and API routes
│   ├── translator.py        # Text translation service
│   ├── templates/           # HTML templates
│   │   ├── base.html        # Base template
│   │   ├── auth/            # Authentication templates
│   │   └── main/            # Main application templates
│   └── static/              # Static files
│       ├── css/             # Custom styles
│       └── js/              # JavaScript files
├── data/                    # Data files
├── models/                  # ML model files
├── instance/                # Database files
├── requirements.txt         # Python dependencies
├── run.py                   # Application entry point
├── create_admin.py          # Admin user creation script
└── README.md               # This file
```

## Installation

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure External Data Sources (Optional but Recommended)

The system can fetch real-time data from external APIs. To enable this:

#### OpenWeatherMap API (Weather Data)
1. Get a free API key from [OpenWeatherMap](https://openweathermap.org/api)
2. Set the environment variable:
   ```bash
   export OPENWEATHER_API_KEY=your-api-key-here
   ```

#### OpenAQ API (Air Quality Data)
- No API key required (free service)
- Configure your city and country:
  ```bash
  export OPENAQ_CITY=Delhi
  export OPENAQ_COUNTRY=IN
  ```

### 3. Set Environment Variables (Optional)

Create a `.env` file in the project root (see `env_example.txt` for reference):

```env
SECRET_KEY=your-secret-key-here
DATABASE_URL=sqlite:///aqi.db
SAFE_AQI_THRESHOLD=100

# WhatsApp Configuration (Optional)
TWILIO_ACCOUNT_SID=your-twilio-sid
TWILIO_AUTH_TOKEN=your-twilio-token
TWILIO_WHATSAPP_FROM=whatsapp:+14155238886

# Or use Meta WhatsApp API
META_WHATSAPP_PHONE_NUMBER_ID=your-phone-number-id
META_WHATSAPP_ACCESS_TOKEN=your-access-token
```

### 4. Initialize Database

```bash
python run.py
```

This will create the database and tables automatically.

### 5. Create Admin User

```bash
python create_admin.py
```

This creates an admin user with:
- Email: `admin@aqi-system.com`
- Password: `admin123`

**Important**: Change the admin password after first login!

### 6. Test External Data Integration (Optional)

```bash
python test_external_data.py
```

This will test the external data sources and create initial data files.

## Usage

### Starting the Application

```bash
python run.py
```

The application will be available at `http://127.0.0.1:8000`

### User Registration

1. Visit the home page
2. Click "Register" to create a new account
3. Fill in your details including health conditions and language preferences
4. Login to access your personalized dashboard

### Admin Panel

1. Login with admin credentials
2. Access the admin panel to:
   - View all subscribers
   - Export user data as CSV
   - Trigger manual alerts
   - Monitor system activity

### API Endpoints

#### Public Endpoints
- `GET /` - Home page
- `GET /predict` - Get AQI forecasts (JSON)
- `POST /alerts` - Trigger alerts (JSON)

#### Authentication Endpoints
- `GET /auth/login` - Login page
- `POST /auth/login` - Login form submission
- `GET /auth/register` - Registration page
- `POST /auth/register` - Registration form submission
- `GET /auth/logout` - Logout
- `GET /auth/profile` - User profile page
- `POST /auth/profile` - Update profile

#### Protected Endpoints
- `GET /dashboard` - User dashboard (login required)
- `GET /admin` - Admin panel (admin role required)

#### Admin API Endpoints
- `GET /api/admin/users` - Get all users
- `GET /api/admin/alerts` - Get recent alerts
- `GET /api/admin/export-users` - Export users as CSV
- `DELETE /api/admin/users/<id>` - Delete user

## Database Schema

### Users Table
- `id` - Primary key
- `name` - User's full name
- `email` - Unique email address
- `password_hash` - Hashed password
- `phone` - Phone number (E.164 format)
- `age` - User's age
- `health_condition` - Health condition (asthma, copd, heart, etc.)
- `language` - Preferred language code
- `role` - User role (user/admin)
- `created_at` - Account creation timestamp
- `updated_at` - Last update timestamp
- `is_active` - Account status

### Alerts Table
- `id` - Primary key
- `user_id` - Foreign key to users table
- `aqi_level` - AQI level that triggered the alert
- `message` - Alert message sent to user
- `timestamp` - When the alert was sent
- `status` - Alert status (sent/failed/pending)
- `notification_provider` - Provider used (twilio/meta)

## External Data Sources

The system integrates with external APIs to fetch real-time air quality and weather data:

### Air Quality Data Sources
- **OpenAQ API**: Free air quality data from monitoring stations worldwide
- **Fallback**: Synthetic data generation when external sources are unavailable

### Weather Data Sources
- **OpenWeatherMap API**: Real-time weather data (requires free API key)
- **Fallback**: Default weather values when API is not configured

### Data Fetching
- **Automatic**: Data is fetched every hour by default (configurable)
- **Manual**: Admin can trigger immediate data fetch from the admin panel
- **Storage**: Data is saved to `data/aqi_history.csv` for ML model training

### Configuration Options
```env
# Data fetching interval (hours)
DATA_FETCH_INTERVAL_HOURS=1

# OpenAQ settings
OPENAQ_CITY=Delhi
OPENAQ_COUNTRY=IN

# Weather API settings
OPENWEATHER_API_KEY=your-api-key
WEATHER_CITY=Delhi
WEATHER_COUNTRY_CODE=IN
```

## Configuration

### AQI Thresholds
- **Good**: 0-50
- **Moderate**: 51-100
- **Unhealthy for Sensitive Groups**: 101-150
- **Unhealthy**: 151-200
- **Very Unhealthy**: 201-300
- **Hazardous**: 300+

### Supported Languages
- English (en)
- Spanish (es)
- French (fr)
- German (de)
- Italian (it)
- Portuguese (pt)
- Chinese (zh)
- Japanese (ja)
- Korean (ko)
- Arabic (ar)
- Hindi (hi)
- Russian (ru)

## Development

### Adding New Features

1. **New Routes**: Add to `app/routes.py`
2. **New Templates**: Add to `app/templates/`
3. **New Models**: Add to `app/models.py`
4. **New Forms**: Add to `app/auth.py`

### Database Migrations

The application uses Flask-Migrate for database migrations:

```bash
flask db init
flask db migrate -m "Description of changes"
flask db upgrade
```

### Testing

Run the application in development mode:

```bash
python run.py
```

## Deployment

### Production Considerations

1. **Environment Variables**: Set all required environment variables
2. **Database**: Use PostgreSQL or MySQL for production
3. **Secret Key**: Use a strong, random secret key
4. **HTTPS**: Enable SSL/TLS for secure communication
5. **WhatsApp API**: Configure proper WhatsApp API credentials

### Docker Deployment (Optional)

Create a `Dockerfile`:

```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["python", "run.py"]
```

## Troubleshooting

### Common Issues

1. **Import Errors**: Ensure all dependencies are installed
2. **Database Errors**: Check database permissions and connection
3. **WhatsApp Not Working**: Verify API credentials and phone number format
4. **Translation Errors**: Check internet connection for Google Translate API

### Logs

Check application logs for detailed error information. The application logs to stdout by default.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is licensed under the MIT License.

## Support

For support and questions, please create an issue in the repository or contact the development team.
