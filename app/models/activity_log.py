from datetime import datetime
import json
from app import db

class ActivityLog(db.Model):
    """Activity logging for user actions"""
    
    __tablename__ = 'activity_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    actor_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True, index=True)
    entity_type = db.Column(db.String(50), nullable=False, index=True)  # 'requirement', 'project', 'user', etc.
    entity_id = db.Column(db.Integer, nullable=False, index=True)
    action = db.Column(db.String(50), nullable=False, index=True)
    activity_metadata = db.Column(db.Text, default='{}', nullable=True)  # JSON string for SQLite compatibility
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    # actor relationship is defined via backref in User model
    
    def __init__(self, actor_user_id=None, entity_type=None, entity_id=None, action=None, activity_metadata=None):
        self.actor_user_id = actor_user_id
        self.entity_type = entity_type
        self.entity_id = entity_id
        self.action = action
        self.activity_metadata = json.dumps(activity_metadata or {})
    
    def __repr__(self):
        return f'<ActivityLog {self.action} on {self.entity_type}:{self.entity_id}>'
    
    @property
    def metadata_dict(self):
        """Get metadata as a dictionary"""
        try:
            return json.loads(self.activity_metadata)
        except (json.JSONDecodeError, TypeError):
            return {}
    
    @metadata_dict.setter
    def metadata_dict(self, value):
        """Set metadata from a dictionary"""
        self.activity_metadata = json.dumps(value or {})
    
    @classmethod
    def log_activity(cls, actor_user_id=None, entity_type=None, entity_id=None, action=None, activity_metadata=None):
        """Convenience method to log an activity"""
        log_entry = cls(
            actor_user_id=actor_user_id,
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            activity_metadata=activity_metadata
        )
        db.session.add(log_entry)
        db.session.commit()
        return log_entry
    
    @classmethod
    def get_recent_activities(cls, limit=10):
        """Get recent activities across all users"""
        return cls.query.order_by(cls.created_at.desc()).limit(limit).all()
    
    def to_dict(self):
        """Convert to dictionary for API responses"""
        return {
            'id': self.id,
            'actor_user_id': self.actor_user_id,
            'entity_type': self.entity_type,
            'entity_id': self.entity_id,
            'action': self.action,
            'activity_metadata': self.metadata_dict,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
