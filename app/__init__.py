from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from .config import Config, ensure_directories

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()


def create_app(config_class: type = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)

    ensure_directories(Config)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    
    # Configure Flask-Login
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'info'

    @login_manager.user_loader
    def load_user(user_id):
        from .models import User
        return User.query.get(int(user_id))

    # Import models to ensure they are registered
    from . import models

    # Register blueprints
    from .routes import bp as main_bp
    from .auth import bp as auth_bp
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix='/auth')

    with app.app_context():
        db.create_all()

    # Start data scheduler for external data fetching
    try:
        from .data_scheduler import start_data_scheduler
        start_data_scheduler(config_class())
        print("✅ Data scheduler started successfully")
    except Exception as e:
        print(f"⚠️  Warning: Could not start data scheduler: {e}")

    return app


