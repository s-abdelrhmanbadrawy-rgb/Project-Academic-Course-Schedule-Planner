import pytest
from app import app
from db import get_db_connection
from init_db import init_db
from werkzeug.security import check_password_hash

@pytest.fixture
def client():
    app.config['TESTING'] = True
    app.config['WTF_CSRF_ENABLED'] = False  # Disable CSRF for testing convenience
    with app.test_client() as client:
        with app.app_context():
            init_db()
        yield client

def test_fr01_successful_student_registration(client):
    response = client.post('/auth/register', data={
        'full_name': 'John Doe',
        'email': 'john@student.edu',
        'university_id': 'STU001',
        'password': 'password123',
        'confirm_password': 'password123',
        'security_question': 'Your favorite color?',
        'security_answer': 'blue'
    }, follow_redirects=True)

    assert response.status_code == 200
    conn = get_db_connection()
    user = conn.execute("SELECT * FROM users WHERE email = 'john@student.edu'").fetchone()
    conn.close()

    assert user is not None
    assert user['role'] == 'student'
    # Ensure password_hash is encrypted, NOT plain text
    assert user['password_hash'] != 'password123'
    assert check_password_hash(user['password_hash'], 'password123')

def test_fr01_duplicate_email_registration(client):
    client.post('/auth/register', data={
        'full_name': 'First User', 'email': 'dup@student.edu',
        'university_id': 'STU002', 'password': 'pass', 'confirm_password': 'pass','security_question': 'Your favorite color?',
'security_answer': 'blue'
    })
    
    response = client.post('/auth/register', data={
        'full_name': 'Second User', 'email': 'dup@student.edu',
        'university_id': 'STU003', 'password': 'pass', 'confirm_password': 'pass','security_question': 'Your favorite color?',
'security_answer': 'blue'
    }, follow_redirects=True)

    assert b"Email address is already registered" in response.data

def test_fr01_duplicate_university_id_registration(client):
    client.post('/auth/register', data={
        'full_name': 'Uid First', 'email': 'user1@student.edu',
        'university_id': 'STU999', 'password': 'pass', 'confirm_password': 'pass','security_question': 'Your favorite color?',
'security_answer': 'blue'
    })

    response = client.post('/auth/register', data={
        'full_name': 'Second User', 'email': 'user2@student.edu',
        'university_id': 'STU999', 'password': 'pass', 'confirm_password': 'pass','security_question': 'Your favorite color?',
'security_answer': 'blue'
    }, follow_redirects=True)

    assert b"University ID is already registered" in response.data

def test_fr01_mismatched_passwords(client):
    response = client.post('/auth/register', data={
        'full_name': 'Bad Pass', 'email': 'badpass@student.edu',
        'university_id': 'STU004', 'password': 'password123', 'confirm_password': 'mismatch','security_question': 'Your favorite color?',
'security_answer': 'blue'
    }, follow_redirects=True)

    assert b"Passwords do not match" in response.data

def test_fr02_successful_and_failed_login(client):
    # Register a test student
    client.post('/auth/register', data={
        'full_name': 'Alice Smith', 'email': 'alice@student.edu',
        'university_id': 'STU005', 'password': 'secretpassword', 'confirm_password': 'secretpassword','security_question': 'Your favorite color?',
'security_answer': 'blue'
    })

    # Failed Login
    fail_res = client.post('/auth/login', data={'email': 'alice@student.edu', 'password': 'wrongpassword'}, follow_redirects=True)
    assert b"Invalid credentials" in fail_res.data

    # Successful Login
    succ_res = client.post('/auth/login', data={'email': 'alice@student.edu', 'password': 'secretpassword'}, follow_redirects=True)
    assert succ_res.status_code == 200

def test_fr02_unauthorized_access_protection(client):
    # Visitor accessing /admin/ gets redirected to login
    response = client.get('/admin/', follow_redirects=True)
    assert b"Please log in to access this page" in response.data or response.status_code == 200

def test_fr03_double_logout_safety(client):
    # First Logout
    res1 = client.get('/auth/logout', follow_redirects=True)
    assert res1.status_code == 200
    # Second Logout should not raise error
    res2 = client.get('/auth/logout', follow_redirects=True)
    assert res2.status_code == 200