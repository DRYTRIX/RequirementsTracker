from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app
from flask_login import login_required, current_user
from app.models import Project, Requirement, ActivityLog, User
from app import db
import json

projects_bp = Blueprint('projects', __name__)

@projects_bp.route('/projects')
@login_required
def list_projects():
    """List all projects"""
    page = request.args.get('page', 1, type=int)
    status_filter = request.args.get('status', 'active')
    
    query = Project.query
    if status_filter == 'active':
        query = query.filter_by(status='active')
    elif status_filter == 'archived':
        query = query.filter_by(status='archived')
    elif status_filter == 'completed':
        query = query.filter_by(status='completed')
    
    projects = query.order_by(Project.name).paginate(
        page=page,
        per_page=current_app.config.get('PROJECTS_PER_PAGE', 20),
        error_out=False
    )
    
    return render_template('projects/list.html', projects=projects, status_filter=status_filter)

@projects_bp.route('/projects/new', methods=['GET', 'POST'])
@login_required
def create_project():
    """Create a new project"""
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        key = request.form.get('key', '').strip().upper()
        description = request.form.get('description', '').strip()
        color = request.form.get('color', '#3B82F6')
        icon = request.form.get('icon', 'folder')
        
        if not name or not key:
            flash('Project name and key are required', 'error')
            return render_template('projects/form.html')
        
        # Check if project key already exists
        if Project.query.filter_by(key=key).first():
            flash(f'Project with key "{key}" already exists', 'error')
            return render_template('projects/form.html')
        
        project = Project(
            name=name,
            key=key,
            description=description,
            color=color,
            icon=icon
        )
        
        db.session.add(project)
        db.session.commit()
        
        # Log activity
        ActivityLog.log_activity(
            actor_user_id=current_user.id,
            entity_type='project',
            entity_id=project.id,
            action='created'
        )
        
        flash(f'Project "{name}" created successfully', 'success')
        return redirect(url_for('projects.view_project', project_id=project.id))
    
    return render_template('projects/form.html')

@projects_bp.route('/projects/<int:project_id>')
@login_required
def view_project(project_id):
    """View project details and requirements"""
    project = Project.query.get_or_404(project_id)
    
    # Get requirements for this project
    page = request.args.get('page', 1, type=int)
    status_filter = request.args.get('status', '')
    owner_filter = request.args.get('owner', '')
    tag_filter = request.args.get('tag', '')
    
    query = project.requirements
    
    if status_filter:
        query = query.filter_by(status=status_filter)
    
    if owner_filter:
        query = query.filter_by(owner_user_id=owner_filter)
    
    if tag_filter:
        # Filter by tag using JSON containment
        query = query.filter(Requirement.tags.contains(f'"{tag_filter}"'))
    
    requirements = query.order_by(Requirement.updated_at.desc()).paginate(
        page=page,
        per_page=current_app.config.get('REQUIREMENTS_PER_PAGE', 20),
        error_out=False
    )
    
    # Get available filters
    owners = User.query.join(Requirement).filter(
        Requirement.project_id == project_id
    ).distinct().all()
    
    # Get all tags from requirements in this project
    all_requirements = Requirement.query.filter_by(project_id=project_id).all()
    all_tags = set()
    for req in all_requirements:
        try:
            req_tags = json.loads(req.tags)
            if isinstance(req_tags, list):
                all_tags.update(req_tags)
        except (json.JSONDecodeError, TypeError):
            continue
    tags = sorted(list(all_tags))
    
    return render_template('projects/view.html',
                         project=project,
                         requirements=requirements,
                         owners=owners,
                         tags=tags,
                         status_filter=status_filter,
                         owner_filter=owner_filter,
                         tag_filter=tag_filter,
                         project_id=project_id)

@projects_bp.route('/projects/<int:project_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_project(project_id):
    """Edit project details"""
    project = Project.query.get_or_404(project_id)
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        key = request.form.get('key', '').strip().upper()
        description = request.form.get('description', '').strip()
        status = request.form.get('status', 'active')
        color = request.form.get('color', '#3B82F6')
        icon = request.form.get('icon', 'folder')
        
        if not name or not key:
            flash('Project name and key are required', 'error')
            return render_template('projects/form.html', project=project)
        
        # Check if project key already exists (excluding current project)
        existing = Project.query.filter_by(key=key).first()
        if existing and existing.id != project.id:
            flash(f'Project with key "{key}" already exists', 'error')
            return render_template('projects/form.html', project=project)
        
        # Update project
        old_name = project.name
        old_status = project.status
        project.name = name
        project.key = key
        project.description = description
        project.status = status
        project.color = color
        project.icon = icon
        
        db.session.commit()
        
        # Log activity
        metadata = {'old_name': old_name, 'new_name': name}
        if old_status != status:
            metadata['old_status'] = old_status
            metadata['new_status'] = status
        
        ActivityLog.log_activity(
            actor_user_id=current_user.id,
            entity_type='project',
            entity_id=project.id,
            action='updated',
            activity_metadata=metadata
        )
        
        flash(f'Project "{name}" updated successfully', 'success')
        return redirect(url_for('projects.view_project', project_id=project.id))
    
    return render_template('projects/form.html', project=project)

@projects_bp.route('/projects/<int:project_id>/archive', methods=['POST'])
@login_required
def archive_project(project_id):
    """Archive a project"""
    project = Project.query.get_or_404(project_id)
    
    if project.status == 'archived':
        flash('Project is already archived', 'info')
    else:
        project.archive()
        
        # Log activity
        ActivityLog.log_activity(
            actor_user_id=current_user.id,
            entity_type='project',
            entity_id=project.id,
            action='archived'
        )
        
        flash(f'Project "{project.name}" archived successfully', 'success')
    
    return redirect(url_for('projects.list_projects'))

@projects_bp.route('/projects/<int:project_id>/unarchive', methods=['POST'])
@login_required
def unarchive_project(project_id):
    """Unarchive a project"""
    project = Project.query.get_or_404(project_id)
    
    if project.status == 'active':
        flash('Project is already active', 'info')
    else:
        project.unarchive()
        
        # Log activity
        ActivityLog.log_activity(
            actor_user_id=current_user.id,
            entity_type='project',
            entity_id=project.id,
            action='unarchived'
        )
        
        flash(f'Project "{project.name}" unarchived successfully', 'success')
    
    return redirect(url_for('projects.list_projects'))

@projects_bp.route('/projects/<int:project_id>/import', methods=['GET', 'POST'])
@login_required
def import_requirements(project_id):
    """Import requirements from file"""
    project = Project.query.get_or_404(project_id)
    
    if request.method == 'POST':
        # Handle file upload and import
        # This would implement the import logic for .feature, CSV, and Markdown files
        flash('Import functionality not yet implemented', 'info')
        return redirect(url_for('projects.view_project', project_id=project.id))
    
    return render_template('projects/import.html', project=project)

@projects_bp.route('/projects/<int:project_id>/export/<format>')
@login_required
def export_requirements(project_id, format):
    """Export requirements from project"""
    project = Project.query.get_or_404(project_id)
    
    # This would implement the export logic for different formats
    flash(f'Export to {format} not yet implemented', 'info')
    return redirect(url_for('projects.view_project', project_id=project.id))
