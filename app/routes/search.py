from flask import Blueprint, render_template, request, current_app, jsonify
from flask_login import login_required, current_user
from app.models import Requirement, Project, User, SavedSearch, ActivityLog, Comment, Link
from app import db
from sqlalchemy import or_, and_, func
from datetime import datetime, timedelta
import json

search_bp = Blueprint('search', __name__)

@search_bp.route('/search')
@login_required
def search():
    """Search requirements"""
    query = request.args.get('query', '').strip()
    project_id = request.args.get('project_id', type=int)
    status = request.args.get('status', '')
    priority = request.args.get('priority', '')
    owner_id = request.args.get('owner_id', type=int)
    tag = request.args.get('tag', '')
    page = request.args.get('page', 1, type=int)
    
    # Advanced filters
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')
    complexity = request.args.get('complexity', '')
    effort_estimation = request.args.get('effort_estimation', '')
    has_comments = request.args.get('has_comments', type=bool)
    has_links = request.args.get('has_links', type=bool)
    sort_by = request.args.get('sort_by', 'updated_at')
    sort_order = request.args.get('sort_order', 'desc')
    
    if not query and not project_id and not status and not priority and not owner_id and not tag:
        # Show empty search page
        projects = Project.query.filter_by(status='active').order_by(Project.name).all()
        users = User.query.order_by(User.username).all()
        
        # Get available tags for filter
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
        
        return render_template('search/index.html',
                             query='',
                             project_id=None,
                             status='',
                             priority='',
                             owner_id=None,
                             tag='',
                             results=None,
                             projects=projects,
                             users=users,
                             tags=tags)
    
    # Build search query
    search_query = Requirement.query
    
    # Text search with fuzzy matching
    if query:
        # Split query into words for better matching
        query_words = query.split()
        conditions = []
        
        for word in query_words:
            if len(word) >= 2:  # Only search for words with 2+ characters
                conditions.append(
                    or_(
                        Requirement.title.ilike(f'%{word}%'),
                        Requirement.gherkin_text.ilike(f'%{word}%'),
                        Requirement.tags.contains(f'"{word}"')
                    )
                )
        
        if conditions:
            search_query = search_query.filter(and_(*conditions))
    
    # Project filter
    if project_id:
        search_query = search_query.filter(Requirement.project_id == project_id)
    
    # Status filter
    if status:
        search_query = search_query.filter(Requirement.status == status)
    
    # Priority filter
    if priority:
        search_query = search_query.filter(Requirement.priority == priority)
    
    # Owner filter
    if owner_id:
        search_query = search_query.filter(Requirement.owner_user_id == owner_id)
    
    # Tag filter
    if tag:
        search_query = search_query.filter(Requirement.tags.contains(f'"{tag}"'))
    
    # Date range filters
    if date_from:
        try:
            date_from_obj = datetime.strptime(date_from, '%Y-%m-%d')
            search_query = search_query.filter(Requirement.created_at >= date_from_obj)
        except ValueError:
            pass
    
    if date_to:
        try:
            date_to_obj = datetime.strptime(date_to, '%Y-%m-%d') + timedelta(days=1)
            search_query = search_query.filter(Requirement.created_at < date_to_obj)
        except ValueError:
            pass
    
    # Complexity filter (based on gherkin text length and structure)
    if complexity:
        if complexity == 'simple':
            search_query = search_query.filter(func.length(Requirement.gherkin_text) < 500)
        elif complexity == 'medium':
            search_query = search_query.filter(
                and_(
                    func.length(Requirement.gherkin_text) >= 500,
                    func.length(Requirement.gherkin_text) < 1000
                )
            )
        elif complexity == 'complex':
            search_query = search_query.filter(func.length(Requirement.gherkin_text) >= 1000)
    
    # Has comments filter
    if has_comments is not None:
        if has_comments:
            search_query = search_query.join(Comment).distinct()
        else:
            search_query = search_query.outerjoin(Comment).filter(Comment.id.is_(None))
    
    # Has links filter
    if has_links is not None:
        if has_links:
            search_query = search_query.join(Link, or_(
                Requirement.id == Link.from_requirement_id,
                Requirement.id == Link.to_requirement_id
            )).distinct()
        else:
            search_query = search_query.outerjoin(Link, or_(
                Requirement.id == Link.from_requirement_id,
                Requirement.id == Link.to_requirement_id
            )).filter(Link.id.is_(None))
    
    # Sorting
    if sort_by == 'title':
        order_col = Requirement.title
    elif sort_by == 'status':
        order_col = Requirement.status
    elif sort_by == 'priority':
        order_col = Requirement.priority
    elif sort_by == 'created_at':
        order_col = Requirement.created_at
    else:
        order_col = Requirement.updated_at
    
    if sort_order == 'asc':
        search_query = search_query.order_by(order_col.asc())
    else:
        search_query = search_query.order_by(order_col.desc())
    
    # Add relevance scoring for text search
    if query:
        # Use a simpler approach for relevance scoring
        search_query = search_query.order_by(
            Requirement.title.ilike(f'%{query}%').desc(),
            Requirement.gherkin_text.ilike(f'%{query}%').desc(),
            Requirement.updated_at.desc()
        )
    
    # Paginate results
    results = search_query.paginate(
        page=page,
        per_page=current_app.config.get('REQUIREMENTS_PER_PAGE', 20),
        error_out=False
    )
    
    # Get filter options
    projects = Project.query.filter_by(status='active').order_by(Project.name).all()
    users = User.query.order_by(User.username).all()
    
    # Get available tags for filter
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
    
    return render_template('search/index.html',
                         query=query,
                         project_id=project_id,
                         status=status,
                         priority=priority,
                         owner_id=owner_id,
                         tag=tag,
                         results=results,
                         projects=projects,
                         users=users,
                         tags=tags)



@search_bp.route('/search/suggestions')
@login_required
def search_suggestions():
    """Get search suggestions for autocomplete"""
    query = request.args.get('query', '').strip()
    
    if not query or len(query) < 2:
        return jsonify([])
    
    # Get title suggestions
    title_suggestions = Requirement.query.filter(
        Requirement.title.ilike(f'%{query}%')
    ).with_entities(Requirement.title).distinct().limit(5).all()
    
    # Get tag suggestions - this is a simplified approach for SQLite
    # We'll get all requirements and filter their tags manually
    all_requirements = Requirement.query.all()
    tag_suggestions = []
    for req in all_requirements:
        try:
            req_tags = json.loads(req.tags)
            if isinstance(req_tags, list):
                for tag in req_tags:
                    if query.lower() in tag.lower() and tag not in [s[0] for s in tag_suggestions]:
                        tag_suggestions.append((tag,))
                        if len(tag_suggestions) >= 5:
                            break
        except (json.JSONDecodeError, TypeError):
            continue
        if len(tag_suggestions) >= 5:
            break
    
    suggestions = []
    
    # Add title suggestions
    for title, in title_suggestions:
        suggestions.append({
            'type': 'title',
            'text': title,
            'display': f'Title: {title}'
        })
    
    # Add tag suggestions
    for tag, in tag_suggestions:
        suggestions.append({
            'type': 'tag',
            'text': tag,
            'display': f'Tag: {tag}'
        })
    
    return jsonify(suggestions[:10])  # Limit to 10 suggestions

@search_bp.route('/search/save', methods=['POST'])
@login_required
def save_search():
    """Save current search as a saved search"""
    name = request.form.get('name', '').strip()
    description = request.form.get('description', '').strip()
    is_public = request.form.get('is_public', False, type=bool)
    
    if not name:
        return jsonify({'error': 'Search name is required'}), 400
    
    # Get current search parameters
    search_params = {
        'query': request.form.get('query', ''),
        'project_id': request.form.get('project_id', ''),
        'status': request.form.get('status', ''),
        'priority': request.form.get('priority', ''),
        'owner_id': request.form.get('owner_id', ''),
        'tag': request.form.get('tag', ''),
        'date_from': request.form.get('date_from', ''),
        'date_to': request.form.get('date_to', ''),
        'complexity': request.form.get('complexity', ''),
        'has_comments': request.form.get('has_comments', ''),
        'has_links': request.form.get('has_links', ''),
        'sort_by': request.form.get('sort_by', ''),
        'sort_order': request.form.get('sort_order', '')
    }
    
    # Check if search with same name already exists
    existing = SavedSearch.query.filter_by(user_id=current_user.id, name=name).first()
    if existing:
        return jsonify({'error': 'A saved search with this name already exists'}), 400
    
    saved_search = SavedSearch(
        user_id=current_user.id,
        name=name,
        description=description,
        search_params=search_params,
        is_public=is_public
    )
    
    db.session.add(saved_search)
    db.session.commit()
    
    # Log activity
    ActivityLog.log_activity(
        actor_user_id=current_user.id,
        entity_type='saved_search',
        entity_id=saved_search.id,
        action='created'
    )
    
    return jsonify({'success': True, 'id': saved_search.id})

@search_bp.route('/search/saved')
@login_required
def saved_searches():
    """List saved searches"""
    user_searches = SavedSearch.get_user_searches(current_user.id)
    return render_template('search/saved_searches.html', saved_searches=user_searches)

@search_bp.route('/search/saved/<int:search_id>')
@login_required
def load_saved_search(search_id):
    """Load a saved search"""
    saved_search = SavedSearch.query.get_or_404(search_id)
    
    # Check if user can access this search
    if saved_search.user_id != current_user.id and not saved_search.is_public:
        return jsonify({'error': 'Access denied'}), 403
    
    # Redirect to search with saved parameters
    params = saved_search.params_dict
    search_url = url_for('search.search', **params)
    
    return redirect(search_url)

@search_bp.route('/search/saved/<int:search_id>', methods=['DELETE'])
@login_required
def delete_saved_search(search_id):
    """Delete a saved search"""
    saved_search = SavedSearch.query.get_or_404(search_id)
    
    # Check if user owns this search
    if saved_search.user_id != current_user.id:
        return jsonify({'error': 'Access denied'}), 403
    
    db.session.delete(saved_search)
    db.session.commit()
    
    # Log activity
    ActivityLog.log_activity(
        actor_user_id=current_user.id,
        entity_type='saved_search',
        entity_id=search_id,
        action='deleted'
    )
    
    return jsonify({'success': True})

@search_bp.route('/search/export')
@login_required
def export_search_results():
    """Export search results to CSV"""
    # Get search parameters (same as main search)
    query = request.args.get('query', '').strip()
    project_id = request.args.get('project_id', type=int)
    status = request.args.get('status', '')
    priority = request.args.get('priority', '')
    owner_id = request.args.get('owner_id', type=int)
    tag = request.args.get('tag', '')
    
    # Build search query (simplified version)
    search_query = Requirement.query
    
    if query:
        search_query = search_query.filter(
            or_(
                Requirement.title.ilike(f'%{query}%'),
                Requirement.gherkin_text.ilike(f'%{query}%'),
                Requirement.tags.contains(f'"{query}"')
            )
        )
    
    if project_id:
        search_query = search_query.filter(Requirement.project_id == project_id)
    if status:
        search_query = search_query.filter(Requirement.status == status)
    if priority:
        search_query = search_query.filter(Requirement.priority == priority)
    if owner_id:
        search_query = search_query.filter(Requirement.owner_user_id == owner_id)
    if tag:
        search_query = search_query.filter(Requirement.tags.contains(f'"{tag}"'))
    
    requirements = search_query.order_by(Requirement.updated_at.desc()).all()
    
    # Generate CSV
    import csv
    from io import StringIO
    
    output = StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow(['ID', 'Title', 'Project', 'Status', 'Priority', 'Owner', 'Tags', 'Created', 'Updated'])
    
    # Write data
    for req in requirements:
        project_name = req.project.name if req.project else ''
        owner_name = req.owner.username if req.owner else ''
        tags_str = ', '.join(req.tags_list) if req.tags_list else ''
        
        writer.writerow([
            req.id,
            req.title,
            project_name,
            req.status,
            req.priority,
            owner_name,
            tags_str,
            req.created_at.strftime('%Y-%m-%d %H:%M:%S') if req.created_at else '',
            req.updated_at.strftime('%Y-%m-%d %H:%M:%S') if req.updated_at else ''
        ])
    
    output.seek(0)
    
    from flask import Response
    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename=requirements_export.csv'}
    )
