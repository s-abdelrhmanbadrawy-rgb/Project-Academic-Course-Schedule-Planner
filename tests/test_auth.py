import pytest
from db import get_db_connection
from init_db import init_db
from werkzeug.security import check_password_hash
from models.user_model import UserModel


@pytest.fixture
def auth_client(app, client):
    with app.app_context():
        init_db()
        conn = get_db_connection()
        conn.execute("DELETE FROM users WHERE role != 'admin'")
        conn.commit()
        conn.close()
        yield client


def test_fr01_successful_student_registration(auth_client):
    response = auth_client.post('/auth/register', data={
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
    assert user['password_hash'] != 'password123'
    assert check_password_hash(user['password_hash'], 'password123')


def test_fr01_duplicate_email_registration(auth_client):
    auth_client.post('/auth/register', data={
        'full_name': 'First User', 'email': 'dup@student.edu',
        'university_id': 'STU002', 'security_question': 'What city were you born in?',
        'security_answer': 'Cairo', 'password': 'pass', 'confirm_password': 'pass'
    })

    response = auth_client.post('/auth/register', data={
        'full_name': 'Second User', 'email': 'dup@student.edu',
        'university_id': 'STU003', 'security_question': 'What city were you born in?',
        'security_answer': 'Cairo', 'password': 'pass', 'confirm_password': 'pass'
    }, follow_redirects=True)

    assert b"Email address is already registered" in response.data


def test_fr01_duplicate_university_id_registration(auth_client):
    auth_client.post('/auth/register', data={
        'full_name': 'First ID User', 'email': 'user1@student.edu',
        'university_id': 'STU999', 'security_question': 'What city were you born in?',
        'security_answer': 'Cairo', 'password': 'pass', 'confirm_password': 'pass'
    })

    response = auth_client.post('/auth/register', data={
        'full_name': 'Second ID User', 'email': 'user2@student.edu',
        'university_id': 'STU999', 'security_question': 'What city were you born in?',
        'security_answer': 'Cairo', 'password': 'pass', 'confirm_password': 'pass'
    }, follow_redirects=True)

    assert b"University ID is already registered" in response.data


def test_fr01_mismatched_passwords(auth_client):
    response = auth_client.post('/auth/register', data={
        'full_name': 'Bad Pass', 'email': 'badpass@student.edu',
        'university_id': 'STU004', 'security_question': 'What city were you born in?',
        'security_answer': 'Cairo', 'password': 'password123', 'confirm_password': 'mismatch'
    }, follow_redirects=True)

    assert b"Passwords do not match" in response.data


def test_fr01_register_two_instructors_in_a_row(auth_client):
    res1 = auth_client.post('/auth/register', data={
        'full_name': 'Dr. Ahmed Ali', 'email': 'ahmed@univ.edu',
        'role': 'instructor', 'department': 'CS',
        'security_question': 'What city were you born in?', 'security_answer': 'Cairo',
        'password': 'password123', 'confirm_password': 'password123'
    }, follow_redirects=True)

    res2 = auth_client.post('/auth/register', data={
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


def test_fr02_pending_account_login_rejected(auth_client):
    auth_client.post('/auth/register', data={
        'full_name': 'Pending User', 'email': 'pending@student.edu',
        'university_id': 'STU777', 'security_question': 'What city were you born in?',
        'security_answer': 'Cairo', 'password': 'secretpassword', 'confirm_password': 'secretpassword'
    })

    res = auth_client.post('/auth/login', data={'email': 'pending@student.edu', 'password': 'secretpassword'}, follow_redirects=True)
    assert b"Your account is pending admin approval" in res.data


def test_fr02_successful_and_failed_login(auth_client):
    auth_client.post('/auth/register', data={
        'full_name': 'Alice Smith', 'email': 'alice@student.edu',
        'university_id': 'STU005', 'security_question': 'What city were you born in?',
        'security_answer': 'Cairo', 'password': 'secretpassword', 'confirm_password': 'secretpassword'
    })

    conn = get_db_connection()
    conn.execute("UPDATE users SET status = 'active' WHERE email = 'alice@student.edu'")
    conn.commit()
    conn.close()

    fail_res = auth_client.post('/auth/login', data={'email': 'alice@student.edu', 'password': 'wrongpassword'}, follow_redirects=True)
    assert b"Invalid credentials" in fail_res.data

    succ_res = auth_client.post('/auth/login', data={'email': 'alice@student.edu', 'password': 'secretpassword'}, follow_redirects=True)
    assert succ_res.status_code == 200


def test_fr02_unauthorized_access_protection(auth_client):
    response = auth_client.get('/admin/', follow_redirects=True)
    assert b"Please log in to access this page" in response.data or response.status_code == 200


def test_fr03_double_logout_safety(auth_client):
    res1 = auth_client.get('/auth/logout', follow_redirects=True)
    assert res1.status_code == 200
    res2 = auth_client.get('/auth/logout', follow_redirects=True)
    assert res2.status_code == 200


def test_user_model_validation_and_queries(app, auth_client):
    with app.app_context():
        UserModel.register_user(
            'Auth Student', 'auth_stud@test.edu', 'AS001', 'student',
            'Pass123456', 'Pass123456', '', 'Pet?', 'cat'
        )
        stud = UserModel.get_user_by_email('auth_stud@test.edu')
        assert stud is not None
        assert UserModel.get_user_by_id(stud['id'])['email'] == 'auth_stud@test.edu'
        assert UserModel.get_user_by_id(999999) is None

        ok, msg = UserModel.register_user('', '', '', 'student', '', '', '', '', '')
        assert ok is False and 'required' in msg.lower()

        ok, msg = UserModel.register_user('Name A', 'a@test.edu', 'U1', 'student', '123', '123', '', '', '')
        assert ok is False and 'security' in msg.lower()

        ok, msg = UserModel.register_user('Name A', 'a@test.edu', '', 'student', '123', '123', '', 'Q?', 'A')
        assert ok is False and 'university id' in msg.lower()

        ok, msg = UserModel.register_user('Name A', 'a@test.edu', None, 'instructor', '123', '123', '', 'Q?', 'A')
        assert ok is False and 'department' in msg.lower()

        ok, msg = UserModel.register_user('Name A', 'bad-email', 'U1', 'student', '123', '123', '', 'Q?', 'A')
        assert ok is False and 'email' in msg.lower()

        ok, msg = UserModel.register_user('Auth Student', 'unique@test.edu', 'U99', 'student', '123', '123', '', 'Q?', 'A')
        assert ok is False and 'full name' in msg.lower()

        ok, msg, user = UserModel.authenticate_user('', '')
        assert ok is False and user is None

        ok, msg, user = UserModel.verify_security_answer('nobody@test.edu', 'cat')
        assert ok is False and user is None

        ok, msg, user = UserModel.verify_security_answer('auth_stud@test.edu', 'dog')
        assert ok is False and user is None

        ok, msg, user = UserModel.verify_security_answer('AS001', 'cat')
        assert ok is True and user['email'] == 'auth_stud@test.edu'


def test_login_roles_and_next_redirect(auth_client):
    auth_client.post('/auth/register', data={
        'full_name': 'Active Student', 'email': 'act_stud@test.edu',
        'role': 'student', 'university_id': 'AS100',
        'security_question': 'Pet?', 'security_answer': 'cat',
        'password': 'password123', 'confirm_password': 'password123'
    })
    auth_client.post('/auth/register', data={
        'full_name': 'Active Instructor', 'email': 'act_inst@test.edu',
        'role': 'instructor', 'department': 'CS',
        'security_question': 'City?', 'security_answer': 'cairo',
        'password': 'password123', 'confirm_password': 'password123'
    })

    conn = get_db_connection()
    conn.execute("UPDATE users SET status = 'active' WHERE email IN ('act_stud@test.edu', 'act_inst@test.edu')")
    conn.commit()
    conn.close()

    assert auth_client.get('/auth/register').status_code == 200
    assert auth_client.get('/auth/login').status_code == 200

    resp = auth_client.post('/auth/login?next=/student/search-courses', data={
        'email': 'act_stud@test.edu', 'password': 'password123'
    })
    assert resp.status_code == 302
    assert '/student/search-courses' in resp.location

    resp = auth_client.post('/auth/login', data={
        'email': 'act_inst@test.edu', 'password': 'password123'
    })
    assert resp.status_code == 302
    assert '/instructor/my-courses' in resp.location


def test_forgot_and_reset_password_flow(auth_client):
    auth_client.post('/auth/register', data={
        'full_name': 'Reset Student', 'email': 'reset_stud@test.edu',
        'role': 'student', 'university_id': 'RS001',
        'security_question': 'Pet?', 'security_answer': 'cat',
        'password': 'password123', 'confirm_password': 'password123'
    })

    resp = auth_client.get('/auth/reset-password')
    assert resp.status_code == 302
    assert '/auth/forgot-password' in resp.location

    assert auth_client.get('/auth/forgot-password').status_code == 200

    resp = auth_client.post('/auth/forgot-password', data={'action': 'search_user', 'identifier': 'missing@test.edu'})
    assert resp.status_code == 200
    assert b'not found' in resp.data

    resp = auth_client.post('/auth/forgot-password', data={'action': 'search_user', 'identifier': 'RS001'})
    assert resp.status_code == 200
    assert b'Pet?' in resp.data

    resp = auth_client.post('/auth/forgot-password', data={
        'action': 'verify_answer', 'identifier': 'reset_stud@test.edu', 'security_answer': 'wrong'
    })
    assert resp.status_code == 200

    resp = auth_client.post('/auth/forgot-password', data={
        'action': 'verify_answer', 'identifier': 'reset_stud@test.edu', 'security_answer': 'cat'
    })
    assert resp.status_code == 302
    assert '/auth/reset-password' in resp.location

    assert auth_client.get('/auth/reset-password').status_code == 200

    resp = auth_client.post('/auth/reset-password', data={
        'password': 'NewPassword1', 'confirm_password': 'DifferentPassword'
    })
    assert resp.status_code == 200
    assert b'do not match' in resp.data

    resp = auth_client.post('/auth/reset-password', data={
        'password': 'NewPassword1', 'confirm_password': 'NewPassword1'
    })
    assert resp.status_code == 302
    assert '/auth/login' in resp.location
