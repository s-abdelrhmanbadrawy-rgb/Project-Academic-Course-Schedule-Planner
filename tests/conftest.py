import os
import sys
import pytest
from werkzeug.security import generate_password_hash

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../src')))

from app import create_app
from db import get_db_connection


@pytest.fixture
def app(tmp_path):
    app = create_app('testing')
    app.config['DATABASE_PATH'] = str(tmp_path / "test_academic.db")

    schema_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '../src/schema.sql'))
    with app.app_context():
        conn = get_db_connection()
        with open(schema_path, 'r', encoding='utf-8') as f:
            conn.executescript(f.read())
        conn.commit()
        conn.close()

    yield app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def login(app, client):
    def _login(email, password='password123'):
        with app.app_context():
            conn = get_db_connection()
            exists = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
            if not exists and email in ("student1@zewailcity.edu.eg", "student2@zewailcity.edu.eg"):
                pw_hash = generate_password_hash(password)
                for uid, name, mail, univ_id in [
                    (1, 'Admin', 'admin@zewailcity.edu.eg', 'A1'),
                    (2, 'Dr. One', 'inst1@zewailcity.edu.eg', 'I1'),
                    (3, 'Dr. Two', 'inst2@zewailcity.edu.eg', 'I2'),
                ]:
                    conn.execute(
                        "INSERT OR IGNORE INTO users (id, full_name, email, university_id, password_hash, role, status) VALUES (?, ?, ?, ?, ?, ?, 'active')",
                        (uid, name, mail, univ_id, pw_hash, 'admin' if uid == 1 else 'instructor')
                    )
                conn.execute(
                    "INSERT OR IGNORE INTO users (id, full_name, email, university_id, password_hash, role, status) VALUES (4, 'Student One', 'student1@zewailcity.edu.eg', 'S1', ?, 'student', 'active')",
                    (pw_hash,)
                )
                conn.execute(
                    "INSERT OR IGNORE INTO users (id, full_name, email, university_id, password_hash, role, status) VALUES (5, 'Student Two', 'student2@zewailcity.edu.eg', 'S2', ?, 'student', 'active')",
                    (pw_hash,)
                )

                courses = [
                    ('CSAI 101', 'Intro to CS', 3, 'CSAI'),
                    ('CSAI 102', 'Data Structures', 3, 'CSAI'),
                    ('MATH 101', 'Calculus I', 3, 'MATH'),
                    ('MATH 201', 'Linear Algebra', 3, 'MATH'),
                    ('PHYS 101', 'Physics I', 3, 'PHYS'),
                    ('ENGL 101', 'English', 2, 'SCH'),
                ]
                conn.executemany(
                    "INSERT OR IGNORE INTO courses (code, name, credits, department) VALUES (?, ?, ?, ?)",
                    courses
                )

                conn.execute("INSERT OR IGNORE INTO prerequisites (course_code, prereq_code) VALUES ('MATH 201', 'MATH 101')")
                conn.execute("INSERT OR IGNORE INTO prerequisites (course_code, prereq_code) VALUES ('CSAI 102', 'CSAI 101')")

                # Offering 8 overlaps with both 4 (Sun,Tue) and 5 (Mon,Wed)
                offerings = [
                    (1, 'CSAI 101', 'S1', 'SPRING', 'Sun,Tue', '08:30', '10:00', 30, 2),
                    (2, 'MATH 101', 'S1', 'SPRING', 'Mon,Wed', '08:30', '10:00', 30, 2),
                    (3, 'ENGL 101', 'S1', 'SPRING', 'Sat,Thu', '08:30', '10:00', 30, 3),
                    (4, 'CSAI 102', 'S1', 'FALL', 'Sun,Tue', '10:00', '11:30', 30, 2),
                    (5, 'CSAI 102', 'S2', 'FALL', 'Mon,Wed', '10:00', '11:30', 2, 2),
                    (6, 'MATH 201', 'S1', 'FALL', 'Sat,Thu', '10:00', '11:30', 30, 3),
                    (7, 'CSAI 101', 'S1', 'SPRING', 'Sun,Tue', '10:00', '11:30', 30, 2),
                    (8, 'PHYS 101', 'S1', 'FALL', 'Sun,Mon,Tue,Wed', '10:00', '11:30', 30, 3),
                    (9, 'PHYS 101', 'S2', 'FALL', 'Mon,Wed', '13:00', '14:30', 30, 3),
                    (10, 'CSAI 101', 'S2', 'FALL', 'Sat,Thu', '13:00', '14:30', 30, 2),
                    (11, 'ENGL 101', 'S2', 'FALL', 'Sun,Tue', '13:00', '14:30', 30, 3),
                ]
                conn.executemany(
                    "INSERT OR IGNORE INTO offerings (id, course_code, section, term, days, start_time, end_time, capacity, instructor_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    offerings
                )

                # student1: (4.0*3 + 3.3*3 + 3.7*2) / 8 = 29.3 / 8 = 3.6625 -> 3.66
                conn.execute("INSERT OR IGNORE INTO student_schedules (user_id, offering_id, grade) VALUES (4, 1, 'A')")
                conn.execute("INSERT OR IGNORE INTO student_schedules (user_id, offering_id, grade) VALUES (4, 2, 'B+')")
                conn.execute("INSERT OR IGNORE INTO student_schedules (user_id, offering_id, grade) VALUES (4, 3, 'A-')")
                conn.execute("INSERT OR IGNORE INTO student_schedules (user_id, offering_id, grade) VALUES (5, 1, 'C+')")
                conn.commit()
            conn.close()

        return client.post(
            '/auth/login',
            data={'email': email, 'password': password},
            follow_redirects=True,
        )
    return _login