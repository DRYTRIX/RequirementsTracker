from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app
from flask_login import login_required, current_user
from app.models import Project, Requirement, RequirementVersion, Comment, Link, ActivityLog, User
from app import db
from app.utils.gherkin_validator import GherkinValidator
import json

requirements_bp = Blueprint('requirements', __name__)

@requirements_bp.route('/requirements')
@login_required
def list_requirements():
    """List all requirements"""
    page = request.args.get('page', 1, type=int)
    project_filter = request.args.get('project', '')
    status_filter = request.args.get('status', '')
    owner_filter = request.args.get('owner', '')
    tag_filter = request.args.get('tag', '')
    
    query = Requirement.query
    
    if project_filter:
        query = query.filter_by(project_id=project_filter)
    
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
    projects = Project.query.filter_by(status='active').order_by(Project.name).all()
    owners = User.query.join(Requirement).distinct().all()
    
    # Get all tags
    all_requirements = Requirement.query.all()
    all_tags = set()
    for req in all_requirements:
        try:
            req_tags = json.loads(req.tags)
            if isinstance(req_tags, list):
                all_tags.update(req_tags)
        except (json.JSONDecodeError, TypeError):
            continue
    tags = sorted(list(all_tags))
    
    return render_template('requirements/list.html',
                         requirements=requirements,
                         projects=projects,
                         owners=owners,
                         tags=tags,
                         project_filter=project_filter,
                         status_filter=status_filter,
                         owner_filter=owner_filter,
                         tag_filter=tag_filter)

@requirements_bp.route('/requirements/<int:requirement_id>')
@login_required
def view_requirement(requirement_id):
    """View requirement details"""
    requirement = Requirement.query.get_or_404(requirement_id)
    
    # Get comments for this requirement
    comments = requirement.comments.filter_by(parent_id=None).order_by(Comment.created_at.asc()).all()
    
    # Get linked requirements
    linked_requirements = requirement.get_linked_requirements()
    
    # Get version history
    versions = requirement.versions.order_by(RequirementVersion.version.desc()).all()
    
    return render_template('requirements/view.html',
                         requirement=requirement,
                         comments=comments,
                         linked_requirements=linked_requirements,
                         versions=versions)

@requirements_bp.route('/requirements/new', methods=['GET', 'POST'])
@login_required
def create_requirement():
    """Create a new requirement"""
    project_id = request.args.get('project_id', type=int)
    
    if request.method == 'POST':
        project_id = request.form.get('project_id', type=int)
        title = request.form.get('title', '').strip()
        gherkin_text = request.form.get('gherkin_text', '').strip()
        status = request.form.get('status', 'Draft')
        priority = request.form.get('priority', 'Medium')
        tags = request.form.get('tags', '').strip()
        owner_user_id = request.form.get('owner_user_id', type=int)
        
        if not project_id or not title or not gherkin_text:
            flash('Project, title, and Gherkin text are required', 'error')
            return render_template('requirements/form.html', project_id=project_id)
        
        # Parse tags
        tag_list = [tag.strip() for tag in tags.split(',') if tag.strip()] if tags else []
        
        requirement = Requirement(
            project_id=project_id,
            title=title,
            gherkin_text=gherkin_text,
            status=status,
            priority=priority,
            tags=tag_list,
            owner_user_id=owner_user_id or current_user.id
        )
        
        db.session.add(requirement)
        db.session.commit()
        
        # Log activity
        ActivityLog.log_activity(
            actor_user_id=current_user.id,
            entity_type='requirement',
            entity_id=requirement.id,
            action='created'
        )
        
        flash(f'Requirement "{title}" created successfully', 'success')
        return redirect(url_for('requirements.view_requirement', requirement_id=requirement.id))
    
    # Get available projects for dropdown
    projects = Project.query.filter_by(status='active').order_by(Project.name).all()
    users = User.query.order_by(User.username).all()
    
    # Get Gherkin syntax highlighting CSS
    gherkin_css = GherkinValidator.get_syntax_css()
    
    return render_template('requirements/form.html',
                         project_id=project_id,
                         projects=projects,
                         users=users,
                         gherkin_css=gherkin_css)

@requirements_bp.route('/requirements/<int:requirement_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_requirement(requirement_id):
    """Edit a requirement"""
    requirement = Requirement.query.get_or_404(requirement_id)
    
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        gherkin_text = request.form.get('gherkin_text', '').strip()
        status = request.form.get('status', 'Draft')
        priority = request.form.get('priority', 'Medium')
        tags = request.form.get('tags', '').strip()
        owner_user_id = request.form.get('owner_user_id', type=int)
        
        if not title or not gherkin_text:
            flash('Title and Gherkin text are required', 'error')
            return render_template('requirements/form.html', requirement=requirement)
        
        # Parse tags
        tag_list = [tag.strip() for tag in tags.split(',') if tag.strip()] if tags else []
        
        # Create version before updating
        requirement.create_version()
        
        # Update requirement
        requirement.title = title
        requirement.gherkin_text = gherkin_text
        requirement.status = status
        requirement.priority = priority
        requirement.tags = tag_list
        requirement.owner_user_id = owner_user_id
        
        db.session.commit()
        
        # Log activity
        ActivityLog.log_activity(
            actor_user_id=current_user.id,
            entity_type='requirement',
            entity_id=requirement.id,
            action='updated'
        )
        
        flash(f'Requirement "{title}" updated successfully', 'success')
        return redirect(url_for('requirements.view_requirement', requirement_id=requirement.id))
    
    # Get available users for dropdown
    users = User.query.order_by(User.username).all()
    
    # Get Gherkin syntax highlighting CSS
    gherkin_css = GherkinValidator.get_syntax_css()
    
    return render_template('requirements/form.html',
                         requirement=requirement,
                         users=users,
                         gherkin_css=gherkin_css)

@requirements_bp.route('/requirements/<int:requirement_id>/history')
@login_required
def requirement_history(requirement_id):
    """View requirement version history"""
    requirement = Requirement.query.get_or_404(requirement_id)
    versions = requirement.versions.order_by(RequirementVersion.version.desc()).all()
    
    return render_template('requirements/history.html',
                         requirement=requirement,
                         versions=versions)

@requirements_bp.route('/requirements/<int:requirement_id>/restore/<int:version>', methods=['POST'])
@login_required
def restore_version(requirement_id, version):
    """Restore a previous version of a requirement"""
    requirement = Requirement.query.get_or_404(requirement_id)
    
    try:
        requirement.restore_version(version)
        
        # Log activity
        ActivityLog.log_activity(
            actor_user_id=current_user.id,
            entity_type='requirement',
            entity_id=requirement.id,
            action='restored_version',
            activity_metadata={'version': version}
        )
        
        flash(f'Requirement restored to version {version}', 'success')
    except ValueError as e:
        flash(str(e), 'error')
    
    return redirect(url_for('requirements.requirement_history', requirement_id=requirement.id))

@requirements_bp.route('/requirements/<int:requirement_id>/comments', methods=['POST'])
@login_required
def add_comment(requirement_id):
    """Add a comment to a requirement"""
    requirement = Requirement.query.get_or_404(requirement_id)
    
    text = request.form.get('text', '').strip()
    parent_id = request.form.get('parent_id', type=int)
    
    if not text:
        flash('Comment text is required', 'error')
        return redirect(url_for('requirements.view_requirement', requirement_id=requirement.id))
    
    comment = Comment(
        requirement_id=requirement_id,
        author_user_id=current_user.id,
        text=text,
        parent_id=parent_id
    )
    
    db.session.add(comment)
    db.session.commit()
    
    # Log activity
    ActivityLog.log_activity(
        actor_user_id=current_user.id,
        entity_type='comment',
        entity_id=comment.id,
        action='created',
        activity_metadata={'requirement_id': requirement_id}
    )
    
    flash('Comment added successfully', 'success')
    return redirect(url_for('requirements.view_requirement', requirement_id=requirement.id))

@requirements_bp.route('/requirements/<int:requirement_id>/link', methods=['POST'])
@login_required
def link_requirement(requirement_id):
    """Link this requirement to another requirement"""
    requirement = Requirement.query.get_or_404(requirement_id)
    
    target_id = request.form.get('target_id', type=int)
    link_type = request.form.get('link_type', 'relates-to')
    
    if not target_id:
        flash('Target requirement is required', 'error')
        return redirect(url_for('requirements.view_requirement', requirement_id=requirement.id))
    
    if target_id == requirement_id:
        flash('Cannot link requirement to itself', 'error')
        return redirect(url_for('requirements.view_requirement', requirement_id=requirement.id))
    
    # Check if target requirement exists
    target = Requirement.query.get(target_id)
    if not target:
        flash('Target requirement not found', 'error')
        return redirect(url_for('requirements.view_requirement', requirement_id=requirement.id))
    
    try:
        link = requirement.link_to(target_id, link_type)
        
        # Log activity
        ActivityLog.log_activity(
            actor_user_id=current_user.id,
            entity_type='link',
            entity_id=link.id,
            action='created',
            activity_metadata={'from_requirement_id': requirement_id, 'to_requirement_id': target_id, 'type': link_type}
        )
        
        flash(f'Requirement linked successfully', 'success')
    except Exception as e:
        flash(f'Error creating link: {str(e)}', 'error')
    
    return redirect(url_for('requirements.view_requirement', requirement_id=requirement.id))

@requirements_bp.route('/requirements/<int:requirement_id>/preview')
@login_required
def preview_requirement(requirement_id):
    """Preview requirement Gherkin text"""
    requirement = Requirement.query.get_or_404(requirement_id)
    
    return render_template('requirements/preview.html',
                         requirement=requirement)

@requirements_bp.route('/api/validate-gherkin', methods=['POST'])
@login_required
def validate_gherkin():
    """Validate Gherkin syntax via API"""
    data = request.get_json()
    gherkin_text = data.get('gherkin_text', '')
    
    validation_result = GherkinValidator.validate_gherkin(gherkin_text)
    
    return jsonify(validation_result)

@requirements_bp.route('/api/gherkin-templates')
@login_required
def get_gherkin_templates():
    """Get available Gherkin templates"""
    templates = GherkinValidator.get_gherkin_templates()
    return jsonify(templates)

@requirements_bp.route('/api/highlight-gherkin', methods=['POST'])
@login_required
def highlight_gherkin():
    """Highlight Gherkin syntax via API"""
    data = request.get_json()
    gherkin_text = data.get('gherkin_text', '')
    
    highlighted = GherkinValidator.highlight_syntax(gherkin_text)
    
    return jsonify({'highlighted': highlighted})
