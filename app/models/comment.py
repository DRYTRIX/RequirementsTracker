from datetime import datetime
from app import db

class Comment(db.Model):
    """Comment model for threaded comments on requirements"""
    
    __tablename__ = 'comments'
    
    id = db.Column(db.Integer, primary_key=True)
    requirement_id = db.Column(db.Integer, db.ForeignKey('requirements.id'), nullable=False, index=True)
    author_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    parent_id = db.Column(db.Integer, db.ForeignKey('comments.id'), nullable=True, index=True)
    text = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    replies = db.relationship('Comment', backref=db.backref('parent', remote_side=[id]), 
                            lazy='dynamic', cascade='all, delete-orphan')
    
    def __init__(self, requirement_id, author_user_id, text, parent_id=None):
        self.requirement_id = requirement_id
        self.author_user_id = author_user_id
        self.text = text.strip()
        self.parent_id = parent_id
    
    def __repr__(self):
        return f'<Comment {self.id} on requirement {self.requirement_id}>'
    
    @property
    def is_reply(self):
        """Check if this comment is a reply to another comment"""
        return self.parent_id is not None
    
    @property
    def replies_count(self):
        """Get count of replies to this comment"""
        return self.replies.count()
    
    def get_replies(self):
        """Get all replies to this comment"""
        return self.replies.order_by(Comment.created_at.asc()).all()
    
    def to_dict(self):
        """Convert comment to dictionary for API responses"""
        return {
            'id': self.id,
            'requirement_id': self.requirement_id,
            'author_user_id': self.author_user_id,
            'parent_id': self.parent_id,
            'text': self.text,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'is_reply': self.is_reply,
            'replies_count': self.replies_count
        }
