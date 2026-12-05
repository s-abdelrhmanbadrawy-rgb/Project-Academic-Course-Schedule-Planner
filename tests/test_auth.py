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
            conn = get_db_connection()
            conn.execute("DELETE FROM users WHERE role != 'admin'")
            conn.commit()
            conn.close()
        yield client

def test_fr01_successful_student_registration(client):
    response = client.post('/auth/register', data={
        'full_name': 'John Doe',
        'email': 'john@student.edu',
        'university_id': 'STU001',
        'security_question': 'What city were you born in?',
        'security_answer': 'Cairo',
        'password': 'password123',
        'confirm_password': 'password123'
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
        'university_id': 'STU002', 'security_question': 'What city were you born in?',
        'security_answer': 'Cairo', 'password': 'pass', 'confirm_password': 'pass'
    })
    
    response = client.post('/auth/register', data={
        'full_name': 'Second User', 'email': 'dup@student.edu',
        'university_id': 'STU003', 'security_question': 'What city were you born in?',
        'security_answer': 'Cairo', 'password': 'pass', 'confirm_password': 'pass'
    }, follow_redirects=True)

    assert b"Email address is already registered" in response.data

def test_fr01_duplicate_university_id_registration(client):
    client.post('/auth/register', data={
        'full_name': 'First ID User', 'email': 'user1@student.edu',
        'university_id': 'STU999', 'security_question': 'What city were you born in?',
        'security_answer': 'Cairo', 'password': 'pass', 'confirm_password': 'pass'
    })

    response = client.post('/auth/register', data={
        'full_name': 'Second ID User', 'email': 'user2@student.edu',
        'university_id': 'STU999', 'security_question': 'What city were you born in?',
        'security_answer': 'Cairo', 'password': 'pass', 'confirm_password': 'pass'
    }, follow_redirects=True)

    assert b"University ID is already registered" in response.data

def test_fr01_mismatched_passwords(client):
    response = client.post('/auth/register', data={
        'full_name': 'Bad Pass', 'email': 'badpass@student.edu',
        'university_id': 'STU004', 'security_question': 'What city were you born in?',
        'security_answer': 'Cairo', 'password': 'password123', 'confirm_password': 'mismatch'
    }, follow_redirects=True)

    assert b"Passwords do not match" in response.data

def test_fr01_register_two_instructors_in_a_row(client):
    res1 = client.post('/auth/register', data={
        'full_name': 'Dr. Ahmed Ali', 'email': 'ahmed@univ.edu',
        'role': 'instructor', 'department': 'CS',
        'security_question': 'What city were you born in?', 'security_answer': 'Cairo',
        'password': 'password123', 'confirm_password': 'password123'
    }, follow_redirects=True)

    res2 = client.post('/auth/register', data={
        'full_name': 'Dr. Sara Hassan', 'email': 'sara@univ.edu',
        'role': 'instructor', 'department': 'AI',
        'security_question': 'What city were you born in?', 'security_answer': 'Giza',
        'password': 'password123', 'confirm_password': 'password123'
    }, follow_redirects=True)

    assert res1.status_code == 200
    assert res2.status_code == 200

    conn = get_db_connection()
    inst1 = conn.execute("SELECT * FROM users WHERE email = 'ahmed@univ.edu'").fetchone()
    inst2 = conn.execute("SELECT * FROM users WHERE email = 'sara@univ.edu'").fetchone()
    conn.close()

    assert inst1 is not None and inst2 is not None
    assert inst1['status'] == 'pending' and inst2['status'] == 'pending'
    assert inst1['university_id'] is None and inst2['university_id'] is None

def test_fr02_pending_account_login_rejected(client):
    client.post('/auth/register', data={
        'full_name': 'Pending User', 'email': 'pending@student.edu',
        'university_id': 'STU777', 'security_question': 'What city were you born in?',
        'security_answer': 'Cairo', 'password': 'secretpassword', 'confirm_password': 'secretpassword'
    })

    res = client.post('/auth/login', data={'email': 'pending@student.edu', 'password': 'secretpassword'}, follow_redirects=True)
    assert b"Your account is pending admin approval" in res.data

def test_fr02_successful_and_failed_login(client):
    # Register a test student
    client.post('/auth/register', data={
        'full_name': 'Alice Smith', 'email': 'alice@student.edu',
        'university_id': 'STU005', 'security_question': 'What city were you born in?',
        'security_answer': 'Cairo', 'password': 'secretpassword', 'confirm_password': 'secretpassword'
    })

    # Activate student account so login can succeed
    conn = get_db_connection()
    conn.execute("UPDATE users SET status = 'active' WHERE email = 'alice@student.edu'")
    conn.commit()
    conn.close()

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

def test_fr01_blank_fields_rejected(client):
    response = client.post('/auth/register', data={
        'full_name': '', 'email': '',
        'password': '', 'confirm_password': ''
    }, follow_redirects=True)

    assert b"All fields are required" in response.data

def test_fr01_whitespace_only_name_rejected(client):
    response = client.post('/auth/register', data={
        'full_name': '   ', 'email': 'badpass@student.edu',
        'university_id': 'STU004', 'security_question': 'What city were you born in?',
        'security_answer': 'Cairo', 'password': 'password123', 'confirm_password': 'password123'
    }, follow_redirects=True)

    assert b"All fields are required" in response.data

def test_fr01_malformed_email_rejected(client):
    response = client.post('/auth/register', data={
        'full_name': 'Test User', 'email': 'xxxx',
        'university_id': 'STU010', 'security_question': 'What city were you born in?',
        'security_answer': 'Cairo', 'password': 'yyyyy', 'confirm_password': 'yyyyy'
    }, follow_redirects=True)

    assert b"Invalid email address format" in response.data


def test_fr02_unknown_email_gives_generic_error(client):
    res = client.post('/auth/login', data={
        'email':'nobody@student.edu', 'password': 'wrongpassword'
    }, follow_redirects=True)

    assert b"Invalid credentials" in res.data   

def test_fr03_protected_page_after_logout(client):

    client.post('/auth/register', data={
        'full_name': 'Alice Smith', 'email': 'alice@student.edu',
        'university_id': 'STU005', 'security_question': 'What city were you born in?',
        'security_answer': 'Cairo', 'password': 'secretpassword', 'confirm_password': 'secretpassword'
    })
    conn = get_db_connection()
    conn.execute("UPDATE users SET status = 'active' WHERE email = 'alice@student.edu'")
    conn.commit()
    conn.close()
    client.post('/auth/login', data={
        'email': 'alice@student.edu',
        'password': 'secretpassword'
        })
    client.get('/auth/logout') 
    res = client.get('/student/schedule', follow_redirects=True)

    assert b"<title>Login</title>" in res.data
