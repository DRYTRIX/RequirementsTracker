from flask import current_app, g
from flask_login import current_user
from app.models import Project

def inject_config():
    """Inject configuration variables into template context"""
    return {
        'config': current_app.config,
        'app_name': current_app.config.get('APP_NAME', 'Requirements Tracker'),
        'app_version': current_app.config.get('APP_VERSION', '1.0.0'),
        'REQUIREMENT_STATUSES': current_app.config.get('REQUIREMENT_STATUSES', []),
        'REQUIREMENT_PRIORITIES': current_app.config.get('REQUIREMENT_PRIORITIES', []),
        'LINK_TYPES': current_app.config.get('LINK_TYPES', [])
    }

def inject_user_data():
    """Inject user-related data into template context"""
    if current_user.is_authenticated:
        return {
            'current_user': current_user,
            'sidebar_projects': Project.query.filter_by(status='active').order_by(Project.name).limit(10).all()
        }
    return {
        'current_user': None,
        'sidebar_projects': []
    }
