from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from app.models import User, ActivityLog
from app import db
from datetime import datetime

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Handle user login"""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        
        if not username:
            flash('Please enter a username', 'error')
            return render_template('auth/login.html')
        
        # Find or create user
        user = User.query.filter_by(username=username).first()
        
        if not user:
            # Create new user if self-registration is allowed
            from flask import current_app
            if current_app.config.get('ALLOW_SELF_REGISTER', True):
                user = User(username=username)
                db.session.add(user)
                db.session.commit()
                
                # Log user creation
                ActivityLog.log_activity(
                    actor_user_id=user.id,
                    entity_type='user',
                    entity_id=user.id,
                    action='created'
                )
                
                flash(f'Welcome, {username}! Your account has been created.', 'success')
            else:
                flash('User not found. Please contact an administrator.', 'error')
                return render_template('auth/login.html')
        
        # Update last login
        user.last_login_at = datetime.utcnow()
        db.session.commit()
        
        # Log in user
        login_user(user)
        
        # Log login activity
        ActivityLog.log_activity(
            actor_user_id=user.id,
            entity_type='user',
            entity_id=user.id,
            action='logged_in'
        )
        
        flash(f'Welcome back, {username}!', 'success')
        
        # Redirect to next page or dashboard
        next_page = request.args.get('next')
        if next_page and next_page.startswith('/'):
            return redirect(next_page)
        return redirect(url_for('main.dashboard'))
    
    return render_template('auth/login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    """Handle user logout"""
    username = current_user.username
    
    # Log logout activity
    ActivityLog.log_activity(
        actor_user_id=current_user.id,
        entity_type='user',
        entity_id=current_user.id,
        action='logged_out'
    )
    
    logout_user()
    flash(f'Goodbye, {username}!', 'info')
    return redirect(url_for('auth.login'))

@auth_bp.route('/profile')
@login_required
def profile():
    """Show user profile"""
    return render_template('auth/profile.html')

@auth_bp.route('/profile/edit', methods=['GET', 'POST'])
@login_required
def edit_profile():
    """Edit user profile"""
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        
        # Update email if provided
        if email and email != current_user.email:
            current_user.email = email
            db.session.commit()
            
            # Log profile update
            ActivityLog.log_activity(
                actor_user_id=current_user.id,
                entity_type='user',
                entity_id=current_user.id,
                action='updated_profile'
            )
            
            flash('Profile updated successfully', 'success')
        
        return redirect(url_for('auth.profile'))
    
    return render_template('auth/edit_profile.html')
