from datetime import datetime
from app import db

class Link(db.Model):
    """Link model for requirement traceability"""
    
    __tablename__ = 'links'
    
    id = db.Column(db.Integer, primary_key=True)
    from_requirement_id = db.Column(db.Integer, db.ForeignKey('requirements.id'), nullable=False, index=True)
    to_requirement_id = db.Column(db.Integer, db.ForeignKey('requirements.id'), nullable=False, index=True)
    type = db.Column(db.String(20), nullable=False, index=True)  # 'relates-to', 'depends-on', 'duplicates'
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    def __init__(self, from_requirement_id, to_requirement_id, type='relates-to'):
        self.from_requirement_id = from_requirement_id
        self.to_requirement_id = to_requirement_id
        self.type = type
    
    def __repr__(self):
        return f'<Link {self.from_requirement_id} -> {self.to_requirement_id} ({self.type})>'
    
    @property
    def is_bidirectional(self):
        """Check if this link type is bidirectional"""
        return self.type in ['relates-to', 'duplicates']
    
    def get_related_requirement(self, source_requirement_id):
        """Get the requirement this link connects to from the given source"""
        if self.from_requirement_id == source_requirement_id:
            return self.to_requirement_id
        elif self.to_requirement_id == source_requirement_id:
            return self.from_requirement_id
        else:
            return None
    
    def to_dict(self):
        """Convert link to dictionary for API responses"""
        return {
            'id': self.id,
            'from_requirement_id': self.from_requirement_id,
            'to_requirement_id': self.to_requirement_id,
            'type': self.type,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'is_bidirectional': self.is_bidirectional
        }
