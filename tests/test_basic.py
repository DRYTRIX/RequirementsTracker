import pytest
from app import create_app, db
from app.models import User, Project, Requirement

@pytest.fixture
def app():
    """Create application for testing"""
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()

@pytest.fixture
def client(app):
    """Create test client"""
    return app.test_client()

@pytest.fixture
def runner(app):
    """Create test runner"""
    return app.test_cli_runner()

def test_home_page_redirects_to_login(client):
    """Test that home page redirects to login when not authenticated"""
    response = client.get('/')
    assert response.status_code == 302
    assert '/login' in response.location

def test_login_page_loads(client):
    """Test that login page loads correctly"""
    response = client.get('/login')
    assert response.status_code == 200
    assert b'Requirements Tracker' in response.data

def test_user_creation():
    """Test user model creation"""
    user = User(username='testuser', role='user')
    assert user.username == 'testuser'
    assert user.role == 'user'
    assert user.is_admin == False

def test_admin_user():
    """Test admin user properties"""
    user = User(username='admin', role='admin')
    assert user.is_admin == True

def test_project_creation():
    """Test project model creation"""
    project = Project(
        name='Test Project',
        key='TEST',
        description='A test project',
        color='#3B82F6'
    )
    assert project.name == 'Test Project'
    assert project.key == 'TEST'
    assert project.is_active == True

def test_requirement_creation():
    """Test requirement model creation"""
    requirement = Requirement(
        project_id=1,
        title='Test Requirement',
        gherkin_text='Given a test\nWhen I run it\nThen it should work',
        status='Draft',
        priority='Medium',
        tags=['test', 'example']
    )
    assert requirement.title == 'Test Requirement'
    assert requirement.status == 'Draft'
    assert requirement.priority == 'Medium'
    assert 'test' in requirement.tags

def test_health_endpoint(client):
    """Test health check endpoint"""
    response = client.get('/health')
    assert response.status_code == 200
    data = response.get_json()
    assert 'status' in data

def test_login_with_username(client):
    """Test login with username"""
    response = client.post('/login', data={'username': 'testuser'}, follow_redirects=True)
    assert response.status_code == 200
    # Should redirect to dashboard after successful login

def test_invalid_login(client):
    """Test login with empty username"""
    response = client.post('/login', data={'username': ''})
    assert response.status_code == 200
    assert b'Username is required' in response.data
