import pytest
from werkzeug.security import generate_password_hash
from db import get_db_connection
from models.instructor_models import InstructorModel


@pytest.fixture
def instructor_data(app):
    with app.app_context():
        conn = get_db_connection()
        conn.execute("DELETE FROM student_schedules")
        conn.execute("DELETE FROM offerings")
        conn.execute("DELETE FROM courses")
        conn.execute("DELETE FROM users WHERE email IN ('inst1@test.edu', 'inst2@test.edu', 'stud1@test.edu')")

        conn.execute(
            "INSERT INTO users (full_name, email, university_id, password_hash, role) VALUES (?, ?, ?, ?, ?)",
            ('Instructor One', 'inst1@test.edu', 'INS001', generate_password_hash('Pass123456'), 'instructor')
        )
        conn.execute(
            "INSERT INTO users (full_name, email, university_id, password_hash, role) VALUES (?, ?, ?, ?, ?)",
            ('Instructor Two', 'inst2@test.edu', 'INS002', generate_password_hash('Pass123456'), 'instructor')
        )
        conn.execute(
            "INSERT INTO users (full_name, email, university_id, password_hash, role) VALUES (?, ?, ?, ?, ?)",
            ('Student One', 'stud1@test.edu', 'STU001', generate_password_hash('Pass123456'), 'student')
        )

        inst1_id = conn.execute("SELECT id FROM users WHERE email = 'inst1@test.edu'").fetchone()['id']
        inst2_id = conn.execute("SELECT id FROM users WHERE email = 'inst2@test.edu'").fetchone()['id']
        stud1_id = conn.execute("SELECT id FROM users WHERE email = 'stud1@test.edu'").fetchone()['id']

        conn.execute(
            "INSERT INTO courses (code, name, credits, department) VALUES (?, ?, ?, ?)",
            ('CS101', 'Intro to CS', 3, 'CS')
        )
        conn.execute(
            "INSERT INTO offerings (course_code, section, term, days, start_time, end_time, capacity, instructor_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            ('CS101', 'S1', 'Fall 2026', 'Mon/Wed', '09:00', '10:30', 30, inst1_id)
        )
        offering_id = conn.execute("SELECT id FROM offerings WHERE course_code = 'CS101'").fetchone()['id']

        conn.execute(
            "INSERT INTO student_schedules (user_id, offering_id, grade) VALUES (?, ?, ?)",
            (stud1_id, offering_id, 'N/A')
        )
        schedule_id = conn.execute(
            "SELECT id FROM student_schedules WHERE user_id = ? AND offering_id = ?",
            (stud1_id, offering_id)
        ).fetchone()['id']

        conn.commit()
        conn.close()

        return {
            'inst1_id': inst1_id,
            'inst2_id': inst2_id,
            'stud1_id': stud1_id,
            'offering_id': offering_id,
            'schedule_id': schedule_id,
        }


def login_as(client, user_id, role):
    with client.session_transaction() as sess:
        sess['user_id'] = user_id
        sess['role'] = role


def test_instructor_routes_require_auth_and_role(client, instructor_data):
    resp = client.get('/instructor/my-courses')
    assert resp.status_code == 302
    assert '/auth/login' in resp.location

    login_as(client, instructor_data['stud1_id'], 'student')
    resp = client.get('/instructor/my-courses')
    assert resp.status_code == 302
    assert '/auth/login' in resp.location


def test_my_courses_and_course_details(client, instructor_data):
    login_as(client, instructor_data['inst1_id'], 'instructor')

    resp = client.get('/instructor/my-courses')
    assert resp.status_code == 200
    assert b'CS101' in resp.data

    resp = client.get(f"/instructor/course/{instructor_data['offering_id']}")
    assert resp.status_code == 200
    assert b'Student One' in resp.data

    resp = client.get('/instructor/course/999999')
    assert resp.status_code == 302
    assert '/instructor/my-courses' in resp.location


def test_update_grade_and_drop_student(client, instructor_data):
    login_as(client, instructor_data['inst1_id'], 'instructor')

    resp = client.post('/instructor/update-grade', data={
        'schedule_id': instructor_data['schedule_id'],
        'offering_id': instructor_data['offering_id'],
        'grade': 'A',
    }, follow_redirects=True)
    assert resp.status_code == 200
    assert b'Grade updated successfully!' in resp.data

    resp = client.post('/instructor/drop-student', data={
        'schedule_id': instructor_data['schedule_id'],
        'offering_id': instructor_data['offering_id'],
    }, follow_redirects=True)
    assert resp.status_code == 200
    assert b'Student dropped from course successfully!' in resp.data


def test_instructor_model_unauthorized_actions(app, instructor_data):
    with app.app_context():
        courses = InstructorModel.get_assigned_courses(instructor_data['inst1_id'])
        assert len(courses) == 1

        offering, students = InstructorModel.get_course_enrolled_students(
            instructor_data['offering_id'], instructor_data['inst2_id']
        )
        assert offering is None
        assert students == []

        ok, msg = InstructorModel.update_student_grade(
            instructor_data['schedule_id'], 'B+', instructor_data['inst2_id'], instructor_data['offering_id']
        )
        assert ok is False
        assert 'Unauthorized' in msg

        ok, msg = InstructorModel.remove_student_from_course(
            instructor_data['schedule_id'], instructor_data['inst2_id'], instructor_data['offering_id']
        )
        assert ok is False
        assert 'Unauthorized' in msg