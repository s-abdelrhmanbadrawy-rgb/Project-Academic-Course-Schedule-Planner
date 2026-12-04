import sys
import os
import sqlite3
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../src')))

from app import app
import db
import models.admin_models
from models.admin_models import CourseModel, OfferingModel, PrerequisiteModel, StudentManagementModel


@pytest.fixture
def client(tmp_path):
    app.config['TESTING'] = True
    app.config['SECRET_KEY'] = 'test-secret-key'
    app.config['WTF_CSRF_ENABLED'] = False

    test_db_path = str(tmp_path / "test_academic.db")

    def get_test_db_connection():
        conn = sqlite3.connect(test_db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    orig_get_db = db.get_db_connection
    db.get_db_connection = get_test_db_connection
    models.admin_models.get_db_connection = get_test_db_connection

    schema_path = os.path.join(os.path.dirname(__file__), '../src/schema.sql')
    conn = get_test_db_connection()
    with open(schema_path, 'r', encoding='utf-8') as f:
        conn.executescript(f.read())

    conn.execute("INSERT INTO users (id, full_name, email, password_hash, role, status) VALUES (1, 'Admin User', 'admin@test.com', 'hash', 'admin', 'active')")
    conn.execute("INSERT INTO users (id, full_name, email, password_hash, role, status) VALUES (2, 'Dr. Active', 'active@test.com', 'hash', 'instructor', 'active')")
    conn.execute("INSERT INTO users (id, full_name, email, password_hash, role, status) VALUES (3, 'Dr. Pending', 'pending@test.com', 'hash', 'instructor', 'pending')")
    conn.execute("INSERT INTO users (id, full_name, email, password_hash, role, status) VALUES (4, 'Student User', 'student@test.com', 'hash', 'student', 'active')")

    conn.execute("INSERT INTO courses (code, name, credits, department) VALUES ('CSAI 201', 'Data Structures', 3, 'Computer Science')")
    conn.execute("INSERT INTO courses (code, name, credits, department) VALUES ('CSAI 203', 'Software Engineering', 3, 'Computer Science')")
    conn.execute("INSERT INTO offerings (id, course_code, section, term, days, start_time, end_time, capacity, instructor_id) VALUES (1, 'CSAI 203', 'S1', 'FALL', 'Sun,Tue', '10:00', '11:30', 30, 2)")
    conn.execute("INSERT INTO prerequisites (id, course_code, prereq_code) VALUES (1, 'CSAI 203', 'CSAI 201')")
    
    conn.commit()
    conn.close()

    with app.test_client() as client:
        with client.session_transaction() as sess:
            sess['user_id'] = 1
            sess['role'] = 'admin'

        yield client

    db.get_db_connection = orig_get_db
    models.admin_models.get_db_connection = orig_get_db


# ==========================================
# FR-17: Course Management Tests
# ==========================================

def test_fr17_add_course_validation(client):
    success, msg = CourseModel.add_course("CSAI 301", "Algorithms", "3", "Computer Science")
    assert success is True
    assert "added successfully" in msg.lower()

    success, msg = CourseModel.add_course("CSAI 301", "Algorithms Duplicate", "3", "Computer Science")
    assert success is False
    assert "already exists" in msg.lower()

    success, msg = CourseModel.add_course("CSAI 302", "Web Dev", "abc", "Computer Science")
    assert success is False
    assert "valid whole number" in msg.lower()

    success, msg = CourseModel.add_course("CSAI 303", "Mobile Dev", "0", "Computer Science")
    assert success is False
    assert "at least 1" in msg.lower()


def test_fr17_add_course_empty_fields(client):
    success, msg = CourseModel.add_course("", "Algorithms", "3", "CS")
    assert success is False
    assert "required" in msg.lower()

    success, msg = CourseModel.add_course("CSAI 304", "   ", "3", "CS")
    assert success is False
    assert "required" in msg.lower()
    
    success, msg = CourseModel.add_course("CSAI 305", "Test", "3", "   ")
    assert success is False
    assert "department is required" in msg.lower()


def test_fr17_update_course_success_and_failure(client):
    CourseModel.add_course("CSAI 401", "AI Basics", "3", "CS")

    success, msg = CourseModel.update_course("CSAI 401", "Advanced AI", "4", "AI Dept")
    assert success is True
    assert "updated successfully" in msg.lower()

    updated = CourseModel.get_course_by_code("CSAI 401")
    assert updated['name'] == "Advanced AI"
    assert updated['credits'] == 4

    success, msg = CourseModel.update_course("NON_EXISTENT", "Test", "3", "CS")
    assert success is False
    assert "not found" in msg.lower()


def test_fr17_delete_course_with_references(client):
    success, msg = CourseModel.delete_course("CSAI 203")
    assert success is False
    assert "referenced" in msg.lower() or "offerings" in msg.lower() or "cannot delete" in msg.lower()


# ==========================================
# FR-18: Course Offerings Tests
# ==========================================

def test_fr18_add_offering_negative_capacity_and_nonexistent_course(client):
    success, msg = OfferingModel.add_offering("CSAI 201", "S1", "FALL", "Sun,Tue", "10:00", "11:30", "-5")
    assert success is False
    assert "cannot be negative" in msg.lower()

    success, msg = OfferingModel.add_offering("INVALID999", "S1", "FALL", "Sun,Tue", "10:00", "11:30", "30")
    assert success is False
    assert "does not exist" in msg.lower()


def test_fr18_add_offering_days_and_time_validation(client):
    success, msg = OfferingModel.add_offering("CSAI 201", "S1", "FALL", "Sunday,Tuesday", "10:00", "11:30", "30")
    assert success is False
    assert "invalid day" in msg.lower()

    success, msg = OfferingModel.add_offering("CSAI 201", "S1", "FALL", "Sun,Sun", "10:00", "11:30", "30")
    assert success is False
    assert "duplicate days" in msg.lower()

    success, msg = OfferingModel.add_offering("CSAI 201", "S1", "FALL", "Sun,Tue", "10:00 AM", "11:30 AM", "30")
    assert success is False
    assert "invalid time format" in msg.lower()

    success, msg = OfferingModel.add_offering("CSAI 201", "S1", "FALL", "Sun,Tue", "12:00", "10:00", "30")
    assert success is False
    assert "earlier than end time" in msg.lower()

    success, msg = OfferingModel.add_offering("CSAI 203", "S1", "FALL", "Mon,Wed", "12:00", "13:30", "20")
    assert success is False
    assert "already exists" in msg.lower()
    
    success, msg = OfferingModel.add_offering("CSAI 201", "S1", "AUTUMN", "Sun,Tue", "10:00", "11:30", "30")
    assert success is False
    assert "invalid term" in msg.lower()


def test_fr18_add_offering_invalid_instructor(client):
    success, msg = OfferingModel.add_offering("CSAI 201", "S1", "FALL", "Mon,Wed", "10:00", "11:30", "30", instructor_id=999)
    assert success is False
    assert "not an instructor" in msg.lower()

    success, msg = OfferingModel.add_offering("CSAI 201", "S1", "FALL", "Mon,Wed", "10:00", "11:30", "30", instructor_id=4)
    assert success is False
    assert "not an instructor" in msg.lower()

    success, msg = OfferingModel.add_offering("CSAI 201", "S1", "FALL", "Mon,Wed", "10:00", "11:30", "30", instructor_id=3)
    assert success is False
    assert "not active" in msg.lower()


def test_fr18_update_offering_success(client):
    success, msg = OfferingModel.update_offering(1, "S2", "SPRING", "Mon,Wed", "09:00", "10:30", "40")
    assert success is True

    offering = OfferingModel.get_offering_by_id(1)
    assert offering['section'] == "S2"
    assert offering['days'] == "Mon,Wed"
    assert offering['capacity'] == 40


def test_fr18_delete_offering_with_enrolled_students(client):
    conn = db.get_db_connection()
    conn.execute("INSERT INTO student_schedules (user_id, offering_id) VALUES (4, 1)")
    conn.commit()
    conn.close()

    success, msg = OfferingModel.delete_offering(1)
    assert success is False
    assert "cannot delete offering because students are enrolled" in msg.lower()


def test_fr18_update_offering_time_with_enrolled_students(client):
    conn = db.get_db_connection()
    conn.execute("INSERT INTO student_schedules (user_id, offering_id) VALUES (4, 1)")
    conn.commit()
    conn.close()

    success, msg = OfferingModel.update_offering(1, "S1", "FALL", "Mon,Wed", "12:00", "13:30", 30)
    assert success is False
    assert "cannot change schedule or term" in msg.lower()


# ==========================================
# FR-19: Prerequisites & Loop Detection Tests
# ==========================================

def test_fr19_prevent_direct_circular_prerequisite(client):
    success, msg = PrerequisiteModel.add_prerequisite("CSAI 201", "CSAI 203")
    assert success is False
    assert "circular" in msg.lower() or "loop" in msg.lower()


def test_fr19_circular_chain_rejected(client):
    CourseModel.add_course("CSAI 301", "Algorithms", "3", "CS")
    PrerequisiteModel.add_prerequisite("CSAI 301", "CSAI 203")

    success, msg = PrerequisiteModel.add_prerequisite("CSAI 201", "CSAI 301")
    assert success is False
    assert "circular" in msg.lower() or "loop" in msg.lower()


def test_fr19_delete_nonexistent_prerequisite(client):
    success, msg = PrerequisiteModel.delete_prerequisite(999)
    assert success is False
    assert "not found" in msg.lower()


# ==========================================
# Admin Account Management Security Tests
# ==========================================

def test_admin_cannot_delete_self(client):
    success, msg = StudentManagementModel.delete_user(admin_id=1, user_id=1)
    assert success is False
    assert "cannot delete your own account" in msg.lower()


def test_admin_cannot_delete_other_admin(client):
    conn = db.get_db_connection()
    conn.execute("INSERT INTO users (id, full_name, email, password_hash, role, status) VALUES (5, 'Admin Two', 'admin2@test.com', 'hash', 'admin', 'active')")
    conn.commit()
    conn.close()

    success, msg = StudentManagementModel.delete_user(admin_id=1, user_id=5)
    assert success is False
    assert "administrator accounts cannot be deleted" in msg.lower()


def test_admin_cannot_change_own_status(client):
    success, msg = StudentManagementModel.update_student_status(admin_id=1, user_id=1, new_status='pending')
    assert success is False
    assert "cannot change your own status" in msg.lower()


def test_update_nonexistent_user_status(client):
    success, msg = StudentManagementModel.update_student_status(admin_id=1, user_id=99, new_status='active')
    assert success is False
    assert "user not found" in msg.lower()


# ==========================================
# Integration Tests for Admin Routes
# ==========================================

def test_admin_dashboard_route(client):
    response = client.get('/admin/')
    assert response.status_code == 200
    assert b"Admin Dashboard" in response.data or b"Courses" in response.data or b"courses" in response.data.lower()


def test_add_offering_route(client):
    response = client.post('/admin/offerings/add', data={
        'course_code': 'CSAI 201',
        'section': 'S2',
        'term': 'FALL',
        'days': 'Sun,Tue',
        'start_time': '12:00',
        'end_time': '13:30',
        'capacity': '25'
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"Offering added successfully!" in response.data or b"added" in response.data.lower() or b"offering" in response.data.lower()