from datetime import datetime
import json
from app import db

class SavedSearch(db.Model):
    """Model for saved search queries"""
    
    __tablename__ = 'saved_searches'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    search_params = db.Column(db.Text, nullable=False)  # JSON string
    is_public = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    user = db.relationship('User', backref='saved_searches')
    
    def __init__(self, user_id, name, search_params, description=None, is_public=False):
        self.user_id = user_id
        self.name = name.strip()
        self.description = description.strip() if description else None
        self.search_params = json.dumps(search_params) if isinstance(search_params, dict) else search_params
        self.is_public = is_public
    
    def __repr__(self):
        return f'<SavedSearch {self.name}>'
    
    @property
    def params_dict(self):
        """Get search parameters as a dictionary"""
        try:
            return json.loads(self.search_params)
        except (json.JSONDecodeError, TypeError):
            return {}
    
    @params_dict.setter
    def params_dict(self, value):
        """Set search parameters from a dictionary"""
        self.search_params = json.dumps(value or {})
    
    def to_dict(self):
        """Convert saved search to dictionary for API responses"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'name': self.name,
            'description': self.description,
            'search_params': self.params_dict,
            'is_public': self.is_public,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    @classmethod
    def get_user_searches(cls, user_id, include_public=True):
        """Get saved searches for a user"""
        query = cls.query.filter_by(user_id=user_id)
        
        if include_public:
            # Also include public searches from other users
            public_searches = cls.query.filter_by(is_public=True).filter(cls.user_id != user_id)
            query = query.union(public_searches)
        
        return query.order_by(cls.updated_at.desc()).all()
    
    @classmethod
    def get_public_searches(cls):
        """Get all public saved searches"""
        return cls.query.filter_by(is_public=True).order_by(cls.updated_at.desc()).all()
