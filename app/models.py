from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from . import db


class User(UserMixin, db.Model):
    __tablename__ = "users"
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    phone = db.Column(db.String(32), nullable=True)  # E.164 format for WhatsApp
    age = db.Column(db.Integer, nullable=True)
    health_condition = db.Column(db.String(120), nullable=True)  # e.g., 'asthma', 'copd', 'heart'
    language = db.Column(db.String(10), nullable=False, default="en")
    role = db.Column(db.String(20), nullable=False, default="user")  # 'user' or 'admin'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)

    def set_password(self, password):
        """Hash and set the user's password."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Check if the provided password matches the user's password."""
        return check_password_hash(self.password_hash, password)

    def is_admin(self):
        """Check if the user has admin privileges."""
        return self.role == 'admin'

    def __repr__(self):
        return f"<User {self.id} {self.name} ({self.email})>"


class Alert(db.Model):
    __tablename__ = "alerts"
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    aqi_level = db.Column(db.Float, nullable=False)
    message = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default="sent")  # 'sent', 'failed', 'pending'
    notification_provider = db.Column(db.String(20), nullable=True)  # 'twilio', 'meta'
    
    # Relationship
    user = db.relationship('User', backref=db.backref('alerts', lazy=True))

    def __repr__(self):
        return f"<Alert {self.id} for User {self.user_id} at {self.timestamp}>"
