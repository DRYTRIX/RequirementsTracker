from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from app import db

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=True, index=True)
    password_hash = db.Column(db.String(255), nullable=True)
    is_admin = db.Column(db.Boolean, default=False, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    last_login_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    owned_requirements = db.relationship('Requirement', backref='owner', lazy='dynamic',
                                        foreign_keys='Requirement.owner_user_id')
    comments = db.relationship('Comment', backref='author', lazy='dynamic')
    activities = db.relationship('ActivityLog', backref='actor', lazy='dynamic')
    
    def __repr__(self):
        return f'<User {self.username}>'
    
    def set_password(self, password):
        """Set password hash"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Check password against hash"""
        if self.password_hash:
            return check_password_hash(self.password_hash, password)
        return False
    
    def get_requirements_count(self):
        """Get count of requirements owned by this user"""
        return self.owned_requirements.count()
    
    def get_recent_activities(self, limit=10):
        """Get recent activities by this user"""
        from .activity_log import ActivityLog
        return self.activities.order_by(ActivityLog.created_at.desc()).limit(limit).all()
    
    @property
    def display_name(self):
        """Get display name for the user"""
        return self.username
    
    @property
    def role(self):
        """Get user role"""
        return 'admin' if self.is_admin else 'user'
    
    def to_dict(self):
        """Convert user to dictionary"""
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'is_admin': self.is_admin,
            'is_active': self.is_active,
            'last_login_at': self.last_login_at.isoformat() if self.last_login_at else None,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
