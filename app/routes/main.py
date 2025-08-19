from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.models import User, Project, Requirement, ActivityLog
from datetime import datetime, timedelta
from app import db
from sqlalchemy import text

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    """Home page - redirect to dashboard if logged in, otherwise to login"""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    return redirect(url_for('auth.login'))

@main_bp.route('/dashboard')
@login_required
def dashboard():
    """Main dashboard showing requirements statistics and recent activity"""
    # Get user's requirements
    user_requirements = current_user.get_requirements_count()
    
    # Get recent requirements
    recent_requirements = Requirement.query.filter_by(owner_user_id=current_user.id).order_by(Requirement.updated_at.desc()).limit(5).all()
    
    # Get recent projects
    recent_projects = Project.query.filter_by(status='active').order_by(Project.updated_at.desc()).limit(5).all()
    
    # Get recent activities
    recent_activities = ActivityLog.get_recent_activities(limit=10)
    
    # Get statistics
    stats = {
        'total_projects': Project.query.filter_by(status='active').count(),
        'total_requirements': Requirement.query.count(),
        'user_requirements': user_requirements,
        'recent_activities': len(recent_activities)
    }
    
    return render_template('main/dashboard.html',
                         stats=stats,
                         recent_requirements=recent_requirements,
                         recent_projects=recent_projects,
                         recent_activities=recent_activities)

@main_bp.route('/about')
def about():
    """About page"""
    return render_template('main/about.html')

@main_bp.route('/help')
def help():
    """Help page"""
    return render_template('main/help.html')

@main_bp.route('/health')
def health_check():
    """Health check endpoint for monitoring"""
    try:
        # Test database connection
        db.session.execute(text('SELECT 1'))
        return {'status': 'healthy', 'timestamp': datetime.utcnow().isoformat()}, 200
    except Exception as e:
        # Don't try to initialize database here - just report the error
        return {'status': 'unhealthy', 'error': str(e)}, 500
