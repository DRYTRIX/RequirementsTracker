#!/usr/bin/env python3
"""
Requirements Tracker Application Entry Point

Copyright (C) 2024 DRYTRIX

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program.  If not, see <https://www.gnu.org/licenses/>.
"""

import os
from app import create_app, db
from app.models import User, Project, Requirement, RequirementVersion, Comment, Link, ActivityLog

app = create_app()

@app.shell_context_processor
def make_shell_context():
    """Make shell context for Flask CLI"""
    return {
        'db': db,
        'User': User,
        'Project': Project,
        'Requirement': Requirement,
        'RequirementVersion': RequirementVersion,
        'Comment': Comment,
        'Link': Link,
        'ActivityLog': ActivityLog
    }

@app.cli.command('init-db')
def init_db():
    """Initialize the database."""
    db.create_all()
    print('Database initialized!')

@app.cli.command('create-admin')
def create_admin():
    """Create an admin user."""
    username = input('Enter admin username: ')
    user = User.query.filter_by(username=username).first()
    if user:
        user.is_admin = True
        db.session.commit()
        print(f'User {username} is now an admin!')
    else:
        user = User(username=username, is_admin=True, is_active=True)
        db.session.add(user)
        db.session.commit()
        print(f'Admin user {username} created!')

@app.cli.command('create-user')
def create_user():
    """Create a new user."""
    username = input('Enter username: ')
    is_admin = input('Is admin? (y/n): ').lower() == 'y'
    
    user = User(username=username, is_admin=is_admin, is_active=True)
    db.session.add(user)
    db.session.commit()
    print(f'User {username} created!')

@app.cli.command('list-users')
def list_users():
    """List all users."""
    users = User.query.all()
    for user in users:
        print(f'{user.id}: {user.username} ({user.role})')

@app.cli.command('create-project')
def create_project():
    """Create a new project."""
    name = input('Enter project name: ')
    key = input('Enter project key: ')
    description = input('Enter project description: ')
    
    project = Project(
        name=name,
        key=key,
        description=description,
        status='active'
    )
    db.session.add(project)
    db.session.commit()
    print(f'Project {name} created!')

@app.cli.command('list-projects')
def list_projects():
    """List all projects."""
    projects = Project.query.all()
    for project in projects:
        print(f'{project.id}: {project.name} ({project.key})')

@app.cli.command('stats')
def stats():
    """Show application statistics."""
    users_count = User.query.count()
    projects_count = Project.query.count()
    requirements_count = Requirement.query.count()
    comments_count = Comment.query.count()
    activities_count = ActivityLog.query.count()
    
    print('Application Statistics:')
    print(f'Users: {users_count}')
    print(f'Projects: {projects_count}')
    print(f'Requirements: {requirements_count}')
    print(f'Comments: {comments_count}')
    print(f'Activities: {activities_count}')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
