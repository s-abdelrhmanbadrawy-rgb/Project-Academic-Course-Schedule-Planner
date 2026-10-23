import sys
import os
import sqlite3
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../src')))

from app import app
import db
import models.admin_models
from models.admin_models import CourseModel, OfferingModel, PrerequisiteModel


@pytest.fixture
def client(tmp_path):
    app.config['TESTING'] = True
    app.config['SECRET_KEY'] = 'test-secret-key'

    # إنشاء قاعدة بيانات SQLite مؤقتة لكل اختبار
    test_db_path = str(tmp_path / "test_academic.db")

    def get_test_db_connection():
        conn = sqlite3.connect(test_db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    # استبدال اتصال الداتابيز الرئيسي بالاتصال المؤقت في db وفي الموديل مباشرة
    orig_get_db = db.get_db_connection
    db.get_db_connection = get_test_db_connection
    models.admin_models.get_db_connection = get_test_db_connection

    # تنفيذ الهيكل schema.sql
    schema_path = os.path.join(os.path.dirname(__file__), '../src/schema.sql')
    conn = get_test_db_connection()
    with open(schema_path, 'r', encoding='utf-8') as f:
        conn.executescript(f.read())

    # إضافة بيانات أولية مجهزة كـ Seed للاختبارات
    conn.execute("INSERT INTO courses (code, name, credits, department) VALUES ('CSAI 201', 'Data Structures', 3, 'Computer Science')")
    conn.execute("INSERT INTO courses (code, name, credits, department) VALUES ('CSAI 203', 'Software Engineering', 3, 'Computer Science')")
    conn.execute("INSERT INTO offerings (id, course_code, section, term, days, start_time, end_time, capacity) VALUES (1, 'CSAI 203', 'S1', 'Fall 2026', 'ST', '10:00', '11:30', 30)")
    conn.execute("INSERT INTO prerequisites (id, course_code, prereq_code) VALUES (1, 'CSAI 203', 'CSAI 201')")
    
    conn.commit()
    conn.close()

    with app.test_client() as client:
        with client.session_transaction() as sess:
            sess['role'] = 'admin'  # محاكاة صلاحيات الأدمن
        yield client

    # إعادة دالة الاتصال الأصلية
    db.get_db_connection = orig_get_db
    models.admin_models.get_db_connection = orig_get_db


# ==========================================
# FR-17: Course Management Tests
# ==========================================

def test_fr17_add_course_validation(client):
    # Valid course
    success, msg = CourseModel.add_course("CSAI 301", "Algorithms", "3", "Computer Science")
    assert success is True
    assert "added successfully" in msg.lower()

    # Duplicate code
    success, msg = CourseModel.add_course("CSAI 301", "Algorithms Duplicate", "3", "Computer Science")
    assert success is False
    assert "already exists" in msg.lower()

    # Invalid credits (text)
    success, msg = CourseModel.add_course("CSAI 302", "Web Dev", "abc", "Computer Science")
    assert success is False
    assert "valid whole number" in msg.lower()

    # Invalid credits (negative/zero)
    success, msg = CourseModel.add_course("CSAI 303", "Mobile Dev", "0", "Computer Science")
    assert success is False
    assert "at least 1" in msg.lower()


def test_fr17_add_course_empty_fields(client):
    # Empty code
    success, msg = CourseModel.add_course("", "Algorithms", "3", "CS")
    assert success is False
    assert "required" in msg.lower()

    # Empty name
    success, msg = CourseModel.add_course("CSAI 304", "   ", "3", "CS")
    assert success is False
    assert "required" in msg.lower()


def test_fr17_update_course_success_and_failure(client):
    # Add course to update
    CourseModel.add_course("CSAI 401", "AI Basics", "3", "CS")

    # Valid update
    success, msg = CourseModel.update_course("CSAI 401", "Advanced AI", "4", "AI Dept")
    assert success is True
    assert "updated successfully" in msg.lower()

    updated = CourseModel.get_course_by_code("CSAI 401")
    assert updated['name'] == "Advanced AI"
    assert updated['credits'] == 4

    # Non-existent course
    success, msg = CourseModel.update_course("NON_EXISTENT", "Test", "3", "CS")
    assert success is False
    assert "not found" in msg.lower()


def test_fr17_delete_course_with_references(client):
    # Attempt deleting course referenced in prerequisites or offerings
    success, msg = CourseModel.delete_course("CSAI 203")
    assert success is False
    assert "referenced" in msg.lower() or "offerings" in msg.lower() or "cannot delete" in msg.lower()


# ==========================================
# FR-18: Course Offerings Tests
# ==========================================

def test_fr18_add_offering_negative_capacity_and_nonexistent_course(client):
    # Negative capacity
    success, msg = OfferingModel.add_offering("CSAI 201", "S1", "Fall 2026", "MW", "10:00", "11:30", "-5")
    assert success is False
    assert "cannot be negative" in msg.lower()

    # Non-existent course
    success, msg = OfferingModel.add_offering("INVALID999", "S1", "Fall 2026", "MW", "10:00", "11:30", "30")
    assert success is False
    assert "does not exist" in msg.lower()


def test_fr18_add_offering_invalid_schedule_times(client):
    # Start time equal to end time
    success, msg = OfferingModel.add_offering("CSAI 201", "S1", "Fall 2026", "MW", "10:00", "10:00", "30")
    assert success is False
    assert "earlier than end time" in msg.lower() or "before" in msg.lower()

    # Start time later than end time
    success, msg = OfferingModel.add_offering("CSAI 201", "S1", "Fall 2026", "MW", "14:00", "12:00", "30")
    assert success is False
    assert "earlier than end time" in msg.lower() or "before" in msg.lower()


def test_fr18_update_offering_success(client):
    # Valid update on initial fixture offering (ID 1)
    success, msg = OfferingModel.update_offering(1, "S2", "Spring 2027", "MW", "09:00", "10:30", "40")
    assert success is True

    offering = OfferingModel.get_offering_by_id(1)
    assert offering['section'] == "S2"
    assert offering['capacity'] == 40


# ==========================================
# FR-19: Prerequisites & Loop Detection Tests
# ==========================================

def test_fr19_prevent_direct_circular_prerequisite(client):
    # CSAI 203 requires CSAI 201 already exists in mock db.
    # Trying to make CSAI 201 require CSAI 203 should fail!
    success, msg = PrerequisiteModel.add_prerequisite("CSAI 201", "CSAI 203")
    assert success is False
    assert "circular" in msg.lower() or "loop" in msg.lower()


def test_fr19_circular_chain_rejected(client):
    # Setup chain: CSAI 301 -> CSAI 203 -> CSAI 201
    CourseModel.add_course("CSAI 301", "Algorithms", "3", "CS")
    PrerequisiteModel.add_prerequisite("CSAI 301", "CSAI 203")  # 301 requires 203

    # Now attempt to add CSAI 201 -> CSAI 301 (creates loop: 201 -> 301 -> 203 -> 201)
    success, msg = PrerequisiteModel.add_prerequisite("CSAI 201", "CSAI 301")
    assert success is False
    assert "circular" in msg.lower() or "loop" in msg.lower()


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
        'term': 'Fall 2026',
        'days': 'MW',
        'start_time': '12:00',
        'end_time': '13:30',
        'capacity': '25'
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"Offering added successfully!" in response.data or b"added" in response.data.lower() or b"offering" in response.data.lower()