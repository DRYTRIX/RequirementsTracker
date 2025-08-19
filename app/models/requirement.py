from datetime import datetime
import json
from app import db

class Requirement(db.Model):
    """Requirement model for Gherkin-based requirements"""
    
    __tablename__ = 'requirements'
    
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False, index=True)
    title = db.Column(db.String(500), nullable=False, index=True)
    gherkin_text = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default='Draft', nullable=False, index=True)
    priority = db.Column(db.String(20), default='Medium', nullable=False)
    owner_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True, index=True)
    tags = db.Column(db.Text, default='[]', nullable=False)  # JSON string for SQLite compatibility
    version = db.Column(db.Integer, default=1, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    versions = db.relationship('RequirementVersion', backref='requirement', lazy='dynamic', cascade='all, delete-orphan')
    comments = db.relationship('Comment', backref='requirement', lazy='dynamic', cascade='all, delete-orphan')
    outgoing_links = db.relationship('Link', backref='from_requirement', lazy='dynamic', 
                                   foreign_keys='Link.from_requirement_id', cascade='all, delete-orphan')
    incoming_links = db.relationship('Link', backref='to_requirement', lazy='dynamic',
                                   foreign_keys='Link.to_requirement_id', cascade='all, delete-orphan')
    
    def __init__(self, project_id, title, gherkin_text, owner_user_id=None, status='Draft', 
                 priority='Medium', tags=None):
        self.project_id = project_id
        self.title = title.strip()
        self.gherkin_text = gherkin_text.strip()
        self.owner_user_id = owner_user_id
        self.status = status
        self.priority = priority
        self.tags = json.dumps(tags or [])
    
    def __repr__(self):
        return f'<Requirement {self.title[:50]}...>'
    
    @property
    def tags_list(self):
        """Get tags as a list"""
        try:
            return json.loads(self.tags)
        except (json.JSONDecodeError, TypeError):
            return []
    
    @tags_list.setter
    def tags_list(self, value):
        """Set tags from a list"""
        self.tags = json.dumps(value or [])
    
    def create_version(self):
        """Create a new version of this requirement"""
        version = RequirementVersion(
            requirement_id=self.id,
            version=self.version,
            title=self.title,
            gherkin_text=self.gherkin_text,
            status=self.status,
            priority=self.priority,
            tags=self.tags,
            owner_user_id=self.owner_user_id
        )
        db.session.add(version)
        self.version += 1
        db.session.commit()
        return version
    
    def restore_version(self, version_number):
        """Restore a previous version of this requirement"""
        old_version = self.versions.filter_by(version=version_number).first()
        if not old_version:
            raise ValueError(f"Version {version_number} not found")
        
        # Create current version before restoring
        self.create_version()
        
        # Restore from old version
        self.title = old_version.title
        self.gherkin_text = old_version.gherkin_text
        self.status = old_version.status
        self.priority = old_version.priority
        self.tags = old_version.tags
        self.owner_user_id = old_version.owner_user_id
        
        db.session.commit()
        return self
    
    def add_tag(self, tag):
        """Add a tag to this requirement"""
        tags = self.tags_list
        if tag not in tags:
            tags.append(tag)
            self.tags_list = tags
            db.session.commit()
    
    def remove_tag(self, tag):
        """Remove a tag from this requirement"""
        tags = self.tags_list
        if tag in tags:
            tags.remove(tag)
            self.tags_list = tags
            db.session.commit()
    
    def get_linked_requirements(self, link_type=None):
        """Get requirements linked to this one"""
        from .link import Link
        
        # Get requirements where this requirement is the source
        from_links = db.session.query(Requirement).join(
            Link, Requirement.id == Link.to_requirement_id
        ).filter(Link.from_requirement_id == self.id)
        
        # Get requirements where this requirement is the target
        to_links = db.session.query(Requirement).join(
            Link, Requirement.id == Link.from_requirement_id
        ).filter(Link.to_requirement_id == self.id)
        
        # Combine both queries
        query = from_links.union(to_links)
        
        if link_type:
            # For type filtering, we need to use a different approach
            from_links_filtered = db.session.query(Requirement).join(
                Link, Requirement.id == Link.to_requirement_id
            ).filter(
                Link.from_requirement_id == self.id,
                Link.type == link_type
            )
            
            to_links_filtered = db.session.query(Requirement).join(
                Link, Requirement.id == Link.from_requirement_id
            ).filter(
                Link.to_requirement_id == self.id,
                Link.type == link_type
            )
            
            query = from_links_filtered.union(to_links_filtered)
        
        return query.all()
    
    def link_to(self, target_requirement_id, link_type='relates-to'):
        """Create a link to another requirement"""
        from .link import Link
        
        # Check if link already exists
        existing = Link.query.filter_by(
            from_requirement_id=self.id,
            to_requirement_id=target_requirement_id,
            type=link_type
        ).first()
        
        if existing:
            return existing
        
        link = Link(
            from_requirement_id=self.id,
            to_requirement_id=target_requirement_id,
            type=link_type
        )
        db.session.add(link)
        db.session.commit()
        return link
    
    def to_dict(self):
        """Convert requirement to dictionary for API responses"""
        return {
            'id': self.id,
            'project_id': self.project_id,
            'title': self.title,
            'gherkin_text': self.gherkin_text,
            'status': self.status,
            'priority': self.priority,
            'owner_user_id': self.owner_user_id,
            'tags': self.tags_list,
            'version': self.version,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'comments_count': self.comments.count(),
            'versions_count': self.versions.count()
        }

class RequirementVersion(db.Model):
    """Version history for requirements"""
    
    __tablename__ = 'requirement_versions'
    
    id = db.Column(db.Integer, primary_key=True)
    requirement_id = db.Column(db.Integer, db.ForeignKey('requirements.id'), nullable=False, index=True)
    version = db.Column(db.Integer, nullable=False)
    title = db.Column(db.String(500), nullable=False)
    gherkin_text = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), nullable=False)
    priority = db.Column(db.String(20), nullable=False)
    tags = db.Column(db.Text, default='[]', nullable=False)  # JSON string for SQLite compatibility
    owner_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    version_metadata = db.Column(db.Text, default='{}', nullable=True)  # JSON string for SQLite compatibility
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    def __init__(self, requirement_id, version, title, gherkin_text, status, priority, 
                 tags=None, owner_user_id=None, version_metadata=None):
        self.requirement_id = requirement_id
        self.version = version
        self.title = title
        self.gherkin_text = gherkin_text
        self.status = status
        self.priority = priority
        self.tags = json.dumps(tags or [])
        self.owner_user_id = owner_user_id
        self.version_metadata = json.dumps(version_metadata or {})
    
    def __repr__(self):
        return f'<RequirementVersion {self.requirement_id} v{self.version}>'
    
    @property
    def tags_list(self):
        """Get tags as a list"""
        try:
            return json.loads(self.tags)
        except (json.JSONDecodeError, TypeError):
            return []
    
    @property
    def metadata_dict(self):
        """Get metadata as a dictionary"""
        try:
            return json.loads(self.version_metadata)
        except (json.JSONDecodeError, TypeError):
            return {}
    
    def to_dict(self):
        """Convert version to dictionary for API responses"""
        return {
            'id': self.id,
            'requirement_id': self.requirement_id,
            'version': self.version,
            'title': self.title,
            'gherkin_text': self.gherkin_text,
            'status': self.status,
            'priority': self.priority,
            'tags': self.tags_list,
            'owner_user_id': self.owner_user_id,
            'version_metadata': self.metadata_dict,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
