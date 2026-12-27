from flask import Blueprint, render_template, request, jsonify, current_app
from flask_login import login_required, current_user
from app.models import Requirement, Project, User, Comment, Link, ActivityLog
from app import db
from sqlalchemy import func, and_, or_, case, extract
from datetime import datetime, timedelta
import json

analytics_bp = Blueprint('analytics', __name__)

@analytics_bp.route('/analytics')
@login_required
def dashboard():
    """Analytics dashboard"""
    return render_template('analytics/dashboard.html')

@analytics_bp.route('/api/analytics/overview')
@login_required
def overview_stats():
    """Get overview statistics"""
    total_requirements = Requirement.query.count()
    total_projects = Project.query.filter_by(status='active').count()
    total_users = User.query.count()
    
    # Status distribution
    status_stats = db.session.query(
        Requirement.status,
        func.count(Requirement.id).label('count')
    ).group_by(Requirement.status).all()
    
    # Priority distribution
    priority_stats = db.session.query(
        Requirement.priority,
        func.count(Requirement.id).label('count')
    ).group_by(Requirement.priority).all()
    
    # Recent activity (last 30 days)
    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    recent_requirements = Requirement.query.filter(
        Requirement.created_at >= thirty_days_ago
    ).count()
    
    recent_activities = ActivityLog.query.filter(
        ActivityLog.created_at >= thirty_days_ago
    ).count()
    
    return jsonify({
        'total_requirements': total_requirements,
        'total_projects': total_projects,
        'total_users': total_users,
        'recent_requirements': recent_requirements,
        'recent_activities': recent_activities,
        'status_distribution': [{'status': s.status, 'count': s.count} for s in status_stats],
        'priority_distribution': [{'priority': p.priority, 'count': p.count} for p in priority_stats]
    })

@analytics_bp.route('/api/analytics/trends')
@login_required
def trends_data():
    """Get trends data for charts"""
    days = request.args.get('days', 30, type=int)
    start_date = datetime.utcnow() - timedelta(days=days)
    
    # Requirements created over time
    requirements_trend = db.session.query(
        func.date(Requirement.created_at).label('date'),
        func.count(Requirement.id).label('count')
    ).filter(
        Requirement.created_at >= start_date
    ).group_by(
        func.date(Requirement.created_at)
    ).order_by(
        func.date(Requirement.created_at)
    ).all()
    
    # Activity trends
    activity_trend = db.session.query(
        func.date(ActivityLog.created_at).label('date'),
        func.count(ActivityLog.id).label('count')
    ).filter(
        ActivityLog.created_at >= start_date
    ).group_by(
        func.date(ActivityLog.created_at)
    ).order_by(
        func.date(ActivityLog.created_at)
    ).all()
    
    return jsonify({
        'requirements_trend': [{'date': str(r.date), 'count': r.count} for r in requirements_trend],
        'activity_trend': [{'date': str(a.date), 'count': a.count} for a in activity_trend]
    })

@analytics_bp.route('/api/analytics/project-stats')
@login_required
def project_stats():
    """Get project-specific statistics"""
    project_id = request.args.get('project_id', type=int)
    
    if project_id:
        requirements = Requirement.query.filter_by(project_id=project_id)
    else:
        requirements = Requirement.query
    
    # Requirements by project
    project_stats = db.session.query(
        Project.name.label('project_name'),
        func.count(Requirement.id).label('requirement_count'),
        func.avg(func.length(Requirement.gherkin_text)).label('avg_complexity')
    ).join(Requirement).group_by(Project.id, Project.name).all()
    
    # Top contributors
    top_contributors = db.session.query(
        User.username,
        func.count(Requirement.id).label('requirement_count')
    ).join(Requirement).group_by(User.id, User.username).order_by(
        func.count(Requirement.id).desc()
    ).limit(10).all()
    
    return jsonify({
        'project_stats': [{
            'project_name': p.project_name,
            'requirement_count': p.requirement_count,
            'avg_complexity': round(p.avg_complexity or 0, 2)
        } for p in project_stats],
        'top_contributors': [{
            'username': c.username,
            'requirement_count': c.requirement_count
        } for c in top_contributors]
    })

@analytics_bp.route('/api/analytics/quality-metrics')
@login_required
def quality_metrics():
    """Get quality metrics for requirements"""
    # Requirements with comments
    requirements_with_comments = db.session.query(
        func.count(Requirement.id.distinct())
    ).join(Comment).scalar()
    
    total_requirements = Requirement.query.count()
    comment_coverage = (requirements_with_comments / total_requirements * 100) if total_requirements > 0 else 0
    
    # Requirements with links
    requirements_with_links = db.session.query(
        func.count(Requirement.id.distinct())
    ).join(Link, or_(
        Requirement.id == Link.from_requirement_id,
        Requirement.id == Link.to_requirement_id
    )).scalar()
    
    link_coverage = (requirements_with_links / total_requirements * 100) if total_requirements > 0 else 0
    
    # Requirements by complexity
    complexity_stats = db.session.query(
        case(
            (func.length(Requirement.gherkin_text) < 500, 'Simple'),
            (func.length(Requirement.gherkin_text) < 1000, 'Medium'),
            (None, 'Complex')
        ).label('complexity'),
        func.count(Requirement.id).label('count')
    ).group_by('complexity').all()
    
    # Requirements by age
    age_stats = db.session.query(
        case(
            (Requirement.updated_at >= datetime.utcnow() - timedelta(days=7), 'Recent'),
            (Requirement.updated_at >= datetime.utcnow() - timedelta(days=30), 'Recent'),
            (Requirement.updated_at >= datetime.utcnow() - timedelta(days=90), 'Medium'),
            (None, 'Old')
        ).label('age'),
        func.count(Requirement.id).label('count')
    ).group_by('age').all()
    
    return jsonify({
        'comment_coverage': round(comment_coverage, 2),
        'link_coverage': round(link_coverage, 2),
        'complexity_distribution': [{'complexity': c.complexity, 'count': c.count} for c in complexity_stats],
        'age_distribution': [{'age': a.age, 'count': a.count} for a in age_stats]
    })

@analytics_bp.route('/analytics/reports')
@login_required
def reports():
    """Reports page"""
    projects = Project.query.filter_by(status='active').order_by(Project.name).all()
    return render_template('analytics/reports.html', projects=projects)

@analytics_bp.route('/api/analytics/export-report')
@login_required
def export_report():
    """Export analytics report"""
    report_type = request.args.get('type', 'overview')
    
    if report_type == 'overview':
        return generate_overview_report()
    elif report_type == 'project':
        return generate_project_report()
    elif report_type == 'quality':
        return generate_quality_report()
    else:
        return jsonify({'error': 'Invalid report type'}), 400

def generate_overview_report():
    """Generate overview report"""
    # Get all requirements with related data
    requirements = db.session.query(
        Requirement,
        Project.name.label('project_name'),
        User.username.label('owner_name')
    ).outerjoin(Project).outerjoin(User, Requirement.owner_user_id == User.id).all()
    
    # Generate report data
    report_data = {
        'generated_at': datetime.utcnow().isoformat(),
        'total_requirements': len(requirements),
        'requirements': []
    }
    
    for req, project_name, owner_name in requirements:
        report_data['requirements'].append({
            'id': req.id,
            'title': req.title,
            'project': project_name or 'Unknown',
            'status': req.status,
            'priority': req.priority,
            'owner': owner_name or 'Unassigned',
            'tags': req.tags_list,
            'created_at': req.created_at.isoformat() if req.created_at else None,
            'updated_at': req.updated_at.isoformat() if req.updated_at else None,
            'complexity': len(req.gherkin_text)
        })
    
    return jsonify(report_data)

def generate_project_report():
    """Generate project-specific report"""
    project_id = request.args.get('project_id', type=int)
    
    if not project_id:
        return jsonify({'error': 'Project ID required'}), 400
    
    project = Project.query.get_or_404(project_id)
    requirements = Requirement.query.filter_by(project_id=project_id).all()
    
    # Calculate project metrics
    status_counts = {}
    priority_counts = {}
    total_comments = 0
    total_links = 0
    
    for req in requirements:
        status_counts[req.status] = status_counts.get(req.status, 0) + 1
        priority_counts[req.priority] = priority_counts.get(req.priority, 0) + 1
        total_comments += req.comments.count()
        total_links += req.outgoing_links.count() + req.incoming_links.count()
    
    report_data = {
        'project_name': project.name,
        'generated_at': datetime.utcnow().isoformat(),
        'total_requirements': len(requirements),
        'status_distribution': status_counts,
        'priority_distribution': priority_counts,
        'total_comments': total_comments,
        'total_links': total_links,
        'avg_comments_per_requirement': round(total_comments / len(requirements), 2) if requirements else 0,
        'avg_links_per_requirement': round(total_links / len(requirements), 2) if requirements else 0
    }
    
    return jsonify(report_data)

def generate_quality_report():
    """Generate quality metrics report"""
    requirements = Requirement.query.all()
    
    quality_metrics = {
        'total_requirements': len(requirements),
        'requirements_with_comments': 0,
        'requirements_with_links': 0,
        'requirements_with_tags': 0,
        'complexity_distribution': {'simple': 0, 'medium': 0, 'complex': 0},
        'age_distribution': {'recent': 0, 'medium': 0, 'old': 0}
    }
    
    for req in requirements:
        # Check for comments
        if req.comments.count() > 0:
            quality_metrics['requirements_with_comments'] += 1
        
        # Check for links
        if req.outgoing_links.count() > 0 or req.incoming_links.count() > 0:
            quality_metrics['requirements_with_links'] += 1
        
        # Check for tags
        if req.tags_list:
            quality_metrics['requirements_with_tags'] += 1
        
        # Complexity based on gherkin text length
        complexity = len(req.gherkin_text)
        if complexity < 500:
            quality_metrics['complexity_distribution']['simple'] += 1
        elif complexity < 1000:
            quality_metrics['complexity_distribution']['medium'] += 1
        else:
            quality_metrics['complexity_distribution']['complex'] += 1
        
        # Age based on last update
        if req.updated_at:
            days_since_update = (datetime.utcnow() - req.updated_at).days
            if days_since_update <= 30:
                quality_metrics['age_distribution']['recent'] += 1
            elif days_since_update <= 90:
                quality_metrics['age_distribution']['medium'] += 1
            else:
                quality_metrics['age_distribution']['old'] += 1
    
    # Calculate percentages
    total = quality_metrics['total_requirements']
    if total > 0:
        quality_metrics['comment_coverage'] = round(quality_metrics['requirements_with_comments'] / total * 100, 2)
        quality_metrics['link_coverage'] = round(quality_metrics['requirements_with_links'] / total * 100, 2)
        quality_metrics['tag_coverage'] = round(quality_metrics['requirements_with_tags'] / total * 100, 2)
    
    quality_metrics['generated_at'] = datetime.utcnow().isoformat()
    
    return jsonify(quality_metrics)
