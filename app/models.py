from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True)
    api_key = db.Column(db.String(100), unique=True)
    
    # Stats
    total_validations = db.Column(db.Integer, default=0)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    jobs = db.relationship('ValidationJob', backref='user', lazy=True, cascade="all, delete-orphan")
    api_logs = db.relationship('ApiLog', backref='user', lazy=True, cascade="all, delete-orphan")
    activities = db.relationship('ActivityLog', backref='user', lazy=True, cascade="all, delete-orphan")

class ApiLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    email_checked = db.Column(db.String(150), nullable=False)
    status = db.Column(db.String(50)) 
    checks = db.Column(db.JSON) 
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class ValidationJob(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    filename = db.Column(db.String(150), nullable=False)
    description = db.Column(db.String(500), nullable=True)  # User note about the data
    status = db.Column(db.String(50), default='pending') # pending, processing, completed, failed
    total_emails = db.Column(db.Integer, default=0)
    valid_count = db.Column(db.Integer, default=0)
    invalid_count = db.Column(db.Integer, default=0)
    risky_count = db.Column(db.Integer, default=0)
    result_file = db.Column(db.String(150)) # Path to result file
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class ActivityLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    action = db.Column(db.String(50), nullable=False) # LOGIN, LOGOUT, VALIDATE_SINGLE, VALIDATE_BULK, API_KEY
    details = db.Column(db.String(255))
    ip_address = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
