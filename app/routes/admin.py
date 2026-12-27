from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from app.models import User, Project, Requirement, ActivityLog
from app import db
from functools import wraps

admin_bp = Blueprint('admin', __name__)

def admin_required(f):
    """Decorator to require admin access"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            flash('Admin access required', 'error')
            return redirect(url_for('main.dashboard'))
        return f(*args, **kwargs)
    return decorated_function

@admin_bp.route('/admin')
@login_required
@admin_required
def admin_dashboard():
    """Admin dashboard"""
    # Get statistics
    stats = {
        'total_users': User.query.count(),
        'total_projects': Project.query.count(),
        'active_projects': Project.query.filter_by(status='active').count(),
        'total_requirements': Requirement.query.count(),
        'total_activities': ActivityLog.query.count()
    }
    
    # Get recent activities
    recent_activities = ActivityLog.get_recent_activities(limit=20)
    
    # Get recent users
    recent_users = User.query.order_by(User.created_at.desc()).limit(5).all()
    
    return render_template('admin/dashboard.html',
                         stats=stats,
                         recent_activities=recent_activities,
                         recent_users=recent_users)

@admin_bp.route('/admin/users')
@login_required
@admin_required
def list_users():
    """List all users"""
    page = request.args.get('page', 1, type=int)
    users = User.query.order_by(User.username).paginate(
        page=page,
        per_page=current_app.config.get('PROJECTS_PER_PAGE', 20),
        error_out=False
    )
    
    return render_template('admin/users.html', users=users)

@admin_bp.route('/admin/users/new', methods=['GET', 'POST'])
@login_required
@admin_required
def create_user():
    """Create a new user"""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        role = request.form.get('role', 'user')
        is_active = request.form.get('is_active', '1') == '1'
        
        if not username:
            flash('Username is required', 'error')
            return render_template('admin/user_form.html')
        
        if User.query.filter_by(username=username).first():
            flash(f'User "{username}" already exists', 'error')
            return render_template('admin/user_form.html')
        
        user = User(username=username)
        user.is_admin = (role == 'admin')
        user.is_active = is_active
        
        db.session.add(user)
        db.session.commit()
        
        # Log activity
        ActivityLog.log_activity(
            actor_user_id=current_user.id,
            entity_type='user',
            entity_id=user.id,
            action='created',
            activity_metadata={'created_by_admin': True}
        )
        
        flash(f'User "{username}" created successfully', 'success')
        return redirect(url_for('admin.list_users'))
    
    return render_template('admin/user_form.html')

@admin_bp.route('/admin/users/<int:user_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_user(user_id):
    """Edit a user"""
    user = User.query.get_or_404(user_id)
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        role = request.form.get('role', 'user')
        is_active = request.form.get('is_active', '1') == '1'
        
        if not username:
            flash('Username is required', 'error')
            return render_template('admin/user_form.html', user=user)
        
        # Check if username is already taken (excluding current user)
        existing = User.query.filter_by(username=username).first()
        if existing and existing.id != user.id:
            flash(f'Username "{username}" is already taken', 'error')
            return render_template('admin/user_form.html', user=user)
        
        # Update user
        old_username = user.username
        user.username = username
        user.is_admin = (role == 'admin')
        user.is_active = is_active
        
        db.session.commit()
        
        # Log activity
        ActivityLog.log_activity(
            actor_user_id=current_user.id,
            entity_type='user',
            entity_id=user.id,
            action='updated',
            activity_metadata={'updated_by_admin': True, 'old_username': old_username}
        )
        
        flash(f'User "{username}" updated successfully', 'success')
        return redirect(url_for('admin.list_users'))
    
    return render_template('admin/user_form.html', user=user)

@admin_bp.route('/admin/users/<int:user_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_user(user_id):
    """Delete a user"""
    user = User.query.get_or_404(user_id)
    
    if user.id == current_user.id:
        flash('Cannot delete your own account', 'error')
        return redirect(url_for('admin.list_users'))
    
    username = user.username
    db.session.delete(user)
    db.session.commit()
    
    # Log activity
    ActivityLog.log_activity(
        actor_user_id=current_user.id,
        entity_type='user',
        entity_id=user_id,
        action='deleted',
        activity_metadata={'deleted_by_admin': True, 'username': username}
    )
    
    flash(f'User "{username}" deleted successfully', 'success')
    return redirect(url_for('admin.list_users'))

@admin_bp.route('/admin/users/<int:user_id>/activate', methods=['POST'])
@login_required
@admin_required
def activate_user(user_id):
    """Activate a user"""
    user = User.query.get_or_404(user_id)
    
    if user.is_active:
        flash(f'User "{user.username}" is already active', 'info')
        return redirect(url_for('admin.list_users'))
    
    user.is_active = True
    db.session.commit()
    
    # Log activity
    ActivityLog.log_activity(
        actor_user_id=current_user.id,
        entity_type='user',
        entity_id=user.id,
        action='activated',
        activity_metadata={'activated_by_admin': True}
    )
    
    flash(f'User "{user.username}" activated successfully', 'success')
    return redirect(url_for('admin.list_users'))

@admin_bp.route('/admin/users/<int:user_id>/deactivate', methods=['POST'])
@login_required
@admin_required
def deactivate_user(user_id):
    """Deactivate a user"""
    user = User.query.get_or_404(user_id)
    
    if user.id == current_user.id:
        flash('Cannot deactivate your own account', 'error')
        return redirect(url_for('admin.list_users'))
    
    if not user.is_active:
        flash(f'User "{user.username}" is already inactive', 'info')
        return redirect(url_for('admin.list_users'))
    
    user.is_active = False
    db.session.commit()
    
    # Log activity
    ActivityLog.log_activity(
        actor_user_id=current_user.id,
        entity_type='user',
        entity_id=user.id,
        action='deactivated',
        activity_metadata={'deactivated_by_admin': True}
    )
    
    flash(f'User "{user.username}" deactivated successfully', 'success')
    return redirect(url_for('admin.list_users'))

@admin_bp.route('/admin/settings')
@login_required
@admin_required
def settings():
    """Admin settings page"""
    return render_template('admin/settings.html')

@admin_bp.route('/admin/system-info')
@login_required
@admin_required
def system_info():
    """System information page"""
    import os
    import platform
    
    info = {
        'python_version': platform.python_version(),
        'platform': platform.platform(),
        'flask_version': current_app.config.get('FLASK_ENV', 'production'),
        'database_url': current_app.config.get('SQLALCHEMY_DATABASE_URI', '').split('@')[0] + '@***',
        'app_config': {
            'REQUIREMENT_STATUSES': current_app.config.get('REQUIREMENT_STATUSES', []),
            'REQUIREMENT_PRIORITIES': current_app.config.get('REQUIREMENT_PRIORITIES', []),
            'LINK_TYPES': current_app.config.get('LINK_TYPES', []),
            'ALLOW_SELF_REGISTER': current_app.config.get('ALLOW_SELF_REGISTER', True),
            'ADMIN_USERNAMES': current_app.config.get('ADMIN_USERNAMES', [])
        }
    }
    
    return render_template('admin/system_info.html', info=info)
