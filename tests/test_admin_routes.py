import pytest
from werkzeug.security import generate_password_hash
from db import get_db_connection
from init_db import init_db


@pytest.fixture
def admin_data(app, client):
    with app.app_context():
        init_db()
        conn = get_db_connection()
        conn.execute("DELETE FROM prerequisites")
        conn.execute("DELETE FROM student_schedules")
        conn.execute("DELETE FROM offerings")
        conn.execute("DELETE FROM courses")
        conn.execute("DELETE FROM users WHERE email IN ('adm_test@test.edu', 'adm_inst@test.edu', 'adm_stud@test.edu') OR university_id = 'ADM001'")

        conn.execute(
            "INSERT INTO users (full_name, email, university_id, password_hash, role, status) VALUES (?, ?, ?, ?, ?, ?)",
            ('Admin Test', 'adm_test@test.edu', None, generate_password_hash('Pass123456'), 'admin', 'active')
        )
        conn.execute(
            "INSERT INTO users (full_name, email, university_id, password_hash, role, status, department) VALUES (?, ?, ?, ?, ?, ?, ?)",
            ('Admin Inst', 'adm_inst@test.edu', None, generate_password_hash('Pass123456'), 'instructor', 'active', 'CS')
        )
        conn.execute(
            "INSERT INTO users (full_name, email, university_id, password_hash, role, status) VALUES (?, ?, ?, ?, ?, ?)",
            ('Admin Stud', 'adm_stud@test.edu', 'ADM001', generate_password_hash('Pass123456'), 'student', 'pending')
        )
        conn.commit()

        admin_id = conn.execute("SELECT id FROM users WHERE email = 'adm_test@test.edu'").fetchone()['id']
        inst_id = conn.execute("SELECT id FROM users WHERE email = 'adm_inst@test.edu'").fetchone()['id']
        stud_id = conn.execute("SELECT id FROM users WHERE email = 'adm_stud@test.edu'").fetchone()['id']
        conn.close()

        with client.session_transaction() as sess:
            sess['user_id'] = admin_id
            sess['role'] = 'admin'
            sess['full_name'] = 'Admin Test'

        return {
            'client': client,
            'admin_id': admin_id,
            'inst_id': inst_id,
            'stud_id': stud_id,
        }


def test_admin_courses_crud(admin_data):
    client = admin_data['client']

    assert client.get('/admin/').status_code == 200

    resp = client.post('/admin/courses/add', data={
        'code': 'CS201',
        'name': 'Data Structures',
        'credits': '3',
        'department': 'CS',
    })
    assert resp.status_code == 302
    assert '/admin/' in resp.location

    assert client.get('/admin/courses/edit/CS201').status_code == 200

    resp = client.get('/admin/courses/edit/NOPE999')
    assert resp.status_code == 302
    assert '/admin/' in resp.location

    resp = client.post('/admin/courses/edit/CS201', data={
        'name': 'Data Structures Updated',
        'credits': '4',
        'department': 'CS',
    })
    assert resp.status_code == 302
    assert '/admin/' in resp.location

    resp = client.post('/admin/courses/edit/CS201', data={
        'name': '',
        'credits': '4',
        'department': 'CS',
    })
    assert resp.status_code == 302
    assert '/admin/courses/edit/CS201' in resp.location

    resp = client.post('/admin/courses/delete/CS201')
    assert resp.status_code == 302
    assert '/admin/' in resp.location


def test_admin_offerings_crud(app, admin_data):
    client = admin_data['client']
    inst_id = admin_data['inst_id']

    client.post('/admin/courses/add', data={
        'code': 'CS202',
        'name': 'Algorithms',
        'credits': '3',
        'department': 'CS',
    })

    assert client.get('/admin/offerings').status_code == 200

    resp = client.post('/admin/offerings/add', data={
        'course_code': 'CS202',
        'section': 'S1',
        'term': 'FALL',
        'days': 'Mon,Wed',
        'start_time': '10:00',
        'end_time': '11:30',
        'capacity': '30',
        'instructor_id': str(inst_id),
    })
    assert resp.status_code == 302
    assert '/admin/offerings' in resp.location

    with app.app_context():
        conn = get_db_connection()
        offering_id = conn.execute("SELECT id FROM offerings WHERE course_code = 'CS202'").fetchone()['id']
        conn.close()

    assert client.get(f'/admin/offerings/edit/{offering_id}').status_code == 200

    resp = client.get('/admin/offerings/edit/999999')
    assert resp.status_code == 302
    assert '/admin/offerings' in resp.location

    resp = client.post(f'/admin/offerings/edit/{offering_id}', data={
        'section': 'S2',
        'term': 'SPRING',
        'days': 'Tue,Thu',
        'start_time': '12:00',
        'end_time': '13:30',
        'capacity': '40',
        'instructor_id': str(inst_id),
    })
    assert resp.status_code == 302
    assert '/admin/offerings' in resp.location

    resp = client.post(f'/admin/offerings/edit/{offering_id}', data={
        'section': '',
        'term': 'SPRING',
        'days': 'Tue,Thu',
        'start_time': '12:00',
        'end_time': '13:30',
        'capacity': '40',
        'instructor_id': str(inst_id),
    })
    assert resp.status_code == 302
    assert f'/admin/offerings/edit/{offering_id}' in resp.location

    resp = client.post(f'/admin/offerings/delete/{offering_id}')
    assert resp.status_code == 302
    assert '/admin/offerings' in resp.location


def test_admin_prerequisites_crud(app, admin_data):
    client = admin_data['client']

    client.post('/admin/courses/add', data={'code': 'CS100', 'name': 'Intro', 'credits': '3', 'department': 'CS'})
    client.post('/admin/courses/add', data={'code': 'CS200', 'name': 'Intermediate', 'credits': '3', 'department': 'CS'})
    client.post('/admin/courses/add', data={'code': 'CS300', 'name': 'Advanced', 'credits': '3', 'department': 'CS'})

    assert client.get('/admin/prerequisites').status_code == 200

    resp = client.post('/admin/prerequisites/add', data={
        'course_code': 'CS200',
        'prereq_code': 'CS100',
    })
    assert resp.status_code == 302
    assert '/admin/prerequisites' in resp.location

    with app.app_context():
        conn = get_db_connection()
        prereq_id = conn.execute(
            "SELECT id FROM prerequisites WHERE course_code = 'CS200' AND prereq_code = 'CS100'"
        ).fetchone()['id']
        conn.close()

    assert client.get(f'/admin/prerequisites/edit/{prereq_id}').status_code == 200

    resp = client.get('/admin/prerequisites/edit/999999')
    assert resp.status_code == 302
    assert '/admin/prerequisites' in resp.location

    resp = client.post(f'/admin/prerequisites/edit/{prereq_id}', data={
        'prereq_code': 'CS300',
    })
    assert resp.status_code == 302
    assert '/admin/prerequisites' in resp.location

    resp = client.post(f'/admin/prerequisites/edit/{prereq_id}', data={
        'prereq_code': 'CS200',
    })
    assert resp.status_code == 302
    assert f'/admin/prerequisites/edit/{prereq_id}' in resp.location

    resp = client.post(f'/admin/prerequisites/delete/{prereq_id}')
    assert resp.status_code == 302
    assert '/admin/prerequisites' in resp.location


def test_admin_students_management(admin_data):
    client = admin_data['client']
    stud_id = admin_data['stud_id']

    assert client.get('/admin/students').status_code == 200

    resp = client.post(f'/admin/students/status/{stud_id}', data={'status': 'active'})
    assert resp.status_code == 302
    assert '/admin/students' in resp.location

    resp = client.post(f'/admin/students/delete/{stud_id}')
    assert resp.status_code == 302
    assert '/admin/students' in resp.location