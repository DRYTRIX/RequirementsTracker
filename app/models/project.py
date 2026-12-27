from datetime import datetime
from app import db

class Project(db.Model):
    """Project model for requirements management"""
    
    __tablename__ = 'projects'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False, index=True)
    key = db.Column(db.String(50), unique=True, nullable=False, index=True)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='active', nullable=False)  # 'active', 'archived', or 'completed'
    color = db.Column(db.String(7), default='#3B82F6', nullable=False)  # Hex color code
    icon = db.Column(db.String(50), default='folder', nullable=False)  # Icon name
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    requirements = db.relationship('Requirement', backref='project', lazy='dynamic', cascade='all, delete-orphan')
    
    def __init__(self, name, key, description=None, color='#3B82F6', icon='folder'):
        self.name = name.strip()
        self.key = key.upper().strip()
        self.description = description.strip() if description else None
        self.color = color
        self.icon = icon
    
    def __repr__(self):
        return f'<Project {self.name} ({self.key})>'
    
    @property
    def is_active(self):
        """Check if project is active"""
        return self.status == 'active'
    
    @property
    def requirements_count(self):
        """Get total count of requirements in this project"""
        return self.requirements.count()
    
    @property
    def requirements_by_status(self):
        """Get requirements count grouped by status"""
        from .requirement import Requirement
        result = db.session.query(
            Requirement.status,
            db.func.count(Requirement.id)
        ).filter(
            Requirement.project_id == self.id
        ).group_by(Requirement.status).all()
        
        return dict(result)
    
    def get_requirements_by_status(self, status):
        """Get requirements filtered by status"""
        return self.requirements.filter_by(status=status).order_by(
            Requirement.created_at.desc()
        ).all()
    
    def get_requirements_by_owner(self, owner_id):
        """Get requirements filtered by owner"""
        return self.requirements.filter_by(owner_user_id=owner_id).order_by(
            Requirement.created_at.desc()
        ).all()
    
    def get_requirements_by_tag(self, tag):
        """Get requirements filtered by tag"""
        from .requirement import Requirement
        return self.requirements.filter(
            Requirement.tags.contains([tag])
        ).order_by(Requirement.created_at.desc()).all()
    
    def archive(self):
        """Archive the project"""
        self.status = 'archived'
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    def unarchive(self):
        """Unarchive the project"""
        self.status = 'active'
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    def set_status(self, status):
        """Set project status"""
        if status in ['active', 'archived', 'completed']:
            old_status = self.status
            self.status = status
            self.updated_at = datetime.utcnow()
            db.session.commit()
            return old_status
        else:
            raise ValueError(f"Invalid status: {status}. Must be one of: active, archived, completed")
    
    def to_dict(self):
        """Convert project to dictionary for API responses"""
        return {
            'id': self.id,
            'name': self.name,
            'key': self.key,
            'description': self.description,
            'status': self.status,
            'color': self.color,
            'icon': self.icon,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'requirements_count': self.requirements_count,
            'requirements_by_status': self.requirements_by_status
        }
