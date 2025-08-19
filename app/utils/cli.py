import click
from flask.cli import with_appcontext
from app import db
from app.models import User, Project, Requirement, ActivityLog

def register_cli_commands(app):
    """Register CLI commands for the application"""
    
    @app.cli.command()
    @with_appcontext
    def init_db():
        """Initialize the database with tables and default data"""
        db.create_all()
        
        # Create default admin user if it doesn't exist
        admin_username = app.config.get('ADMIN_USERNAMES', ['admin'])[0]
        if not User.query.filter_by(username=admin_username).first():
            admin_user = User(username=admin_username, role='admin')
            db.session.add(admin_user)
            db.session.commit()
            click.echo(f"Created admin user: {admin_username}")
        
        click.echo("Database initialization complete!")
    
    @app.cli.command()
    @with_appcontext
    def create_admin():
        """Create an admin user"""
        username = click.prompt("Enter admin username")
        if not username:
            click.echo("Username cannot be empty")
            return
        
        if User.query.filter_by(username=username).first():
            click.echo(f"User {username} already exists")
            return
        
        user = User(username=username, role='admin')
        db.session.add(user)
        db.session.commit()
        click.echo(f"Created admin user: {username}")
    
    @app.cli.command()
    @with_appcontext
    def create_user():
        """Create a regular user"""
        username = click.prompt("Enter username")
        if not username:
            click.echo("Username cannot be empty")
            return
        
        if User.query.filter_by(username=username).first():
            click.echo(f"User {username} already exists")
            return
        
        user = User(username=username, role='user')
        db.session.add(user)
        db.session.commit()
        click.echo(f"Created user: {username}")
    
    @app.cli.command()
    @with_appcontext
    def list_users():
        """List all users"""
        users = User.query.order_by(User.username).all()
        if not users:
            click.echo("No users found")
            return
        
        click.echo("Users:")
        for user in users:
            status = "Active" if user.is_active else "Inactive"
            role = "Admin" if user.is_admin else "User"
            click.echo(f"  {user.username} ({role}) - {status}")
    
    @app.cli.command()
    @with_appcontext
    def list_projects():
        """List all projects"""
        projects = Project.query.order_by(Project.name).all()
        if not projects:
            click.echo("No projects found")
            return
        
        click.echo("Projects:")
        for project in projects:
            status = "Active" if project.is_active else "Archived"
            click.echo(f"  {project.name} ({project.key}) - {status}")
            click.echo(f"    Requirements: {project.requirements_count}")
    
    @app.cli.command()
    @with_appcontext
    def create_project():
        """Create a new project"""
        name = click.prompt("Enter project name")
        key = click.prompt("Enter project key")
        description = click.prompt("Enter project description (optional)", default="")
        
        if Project.query.filter_by(key=key).first():
            click.echo(f"Project with key {key} already exists")
            return
        
        project = Project(name=name, key=key, description=description)
        db.session.add(project)
        db.session.commit()
        click.echo(f"Created project: {name} ({key})")
    
    @app.cli.command()
    @with_appcontext
    def stats():
        """Show application statistics"""
        total_users = User.query.count()
        total_projects = Project.query.count()
        active_projects = Project.query.filter_by(status='active').count()
        total_requirements = Requirement.query.count()
        total_activities = ActivityLog.query.count()
        
        click.echo("Application Statistics:")
        click.echo(f"  Users: {total_users}")
        click.echo(f"  Projects: {total_projects} (Active: {active_projects})")
        click.echo(f"  Requirements: {total_requirements}")
        click.echo(f"  Activities: {total_activities}")
    
    @app.cli.command()
    @with_appcontext
    def clean_old_activities():
        """Clean old activity logs (older than 90 days)"""
        from datetime import datetime, timedelta
        
        cutoff_date = datetime.utcnow() - timedelta(days=90)
        old_activities = ActivityLog.query.filter(
            ActivityLog.created_at < cutoff_date
        ).all()
        
        count = len(old_activities)
        if count == 0:
            click.echo("No old activities to clean")
            return
        
        for activity in old_activities:
            db.session.delete(activity)
        
        db.session.commit()
        click.echo(f"Cleaned {count} old activities")
