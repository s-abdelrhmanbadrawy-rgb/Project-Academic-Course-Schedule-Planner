import os
import sys
from werkzeug.security import generate_password_hash

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
import sqlite3
import pytest
import db
from app import app as flask_app
schema_path = os.path.join(os.path.dirname(__file__), "..", "src", "schema.sql")

@pytest.fixture
def app(tmp_path):
    db_path = str(tmp_path / "student_test.db")
    flask_app.config["TESTING"] = True
    flask_app.config["WTF_CSRF_ENABLED"] = False
    flask_app.config["DATABASE_PATH"] = db_path
    old_db_path = db.DATABASE_PATH
    db.DATABASE_PATH = db_path
    
    conn = sqlite3.connect(db_path)
    with open(schema_path, "r", encoding="utf-8") as f:
        conn.executescript(f.read())
    pw = generate_password_hash(TEST_PASSWORD)
    users = [
        (1, "Admin User", "admin@zewailcity.edu.eg", None, pw, "admin"),
        (2, "Instructor One", "instr1@zewailcity.edu.eg", None, pw, "instructor"),
        (3, "Instructor Two", "instr2@zewailcity.edu.eg", None, pw, "instructor"),
        (4, "Student One", "student1@zewailcity.edu.eg", "STU001", pw, "student"),
        (5, "Student Two", "student2@zewailcity.edu.eg", "STU002", pw, "student"),
    ]
    courses=[
        ("CSAI 101","Intro to Programming",	3,	"CSAI"),
        ("CSAI 102", "Data Structures", 3, "CSAI"),
        ("MATH 101", "Calculus I", 3, "MATH"),
        ("MATH 201", "Calculus II", 3, "MATH"),
        ("PHYS 101", "Physics I", 3, "PHYS"),
        ("ENGL 101", "Technical Writing", 2,"ENGL")
    ]
    offerings=[
        (1,	"CSAI 101", "S1", "SPRING" ,"Mon,Wed", "09:00", "10:30", 30, 2),
        (2,	"MATH 101", "S1", "SPRING" ,"Mon,Wed", "11:00", "12:30", 30, 2),
        (3,	"ENGL 101",	"S1", "SPRING" ,"Sun,Tue", "13:00", "14:30", 30, 2),
        (4,	"CSAI 102",	"S1",  "FALL"  ,"Sun,Tue", "10:00", "11:30", 30, 2),
	    (5, "CSAI 102",	"S2",  "FALL"  ,"Sun,Tue", "11:30", "13:00", 2,  2),
        (6,	"MATH 201",	"S1",  "FALL"  ,"Thu"	 , "10:00", "11:30", 30, 2),
        (8,	"PHYS 101", "S2",  "FALL"  ,"Sun,Tue", "09:00", "13:00", 30, 2),
        (9, "PHYS 101", "S1",  "FALL"  ,"Mon,Wed", "12:00", "13:30", 30, 2),
        (10,"CSAI 101", "S2",  "FALL"  ,"Mon,Wed", "09:00", "10:30", 30, 2),
        (11,"ENGL 101", "S3",  "FALL"  ,"Mon,Wed", "14:00", "15:30", 30, 2),	
    ]
    prerequisites=[("MATH 201", "MATH 101")]
    student_schedules=[(4, 1, "A"),(4, 2, "B+"),(4, 3, "A-"),(5, 1, "C+")]
    conn.executemany(
        "INSERT INTO users (id, full_name, email, university_id, password_hash, role) VALUES (?, ?, ?, ?, ?, ?)",
        users,
    )
    conn.executemany(
        "INSERT INTO courses (code, name, credits, department) VALUES(?, ?, ?, ?)",
        courses,
    )
    conn.executemany(
        "INSERT INTO offerings (id, course_code, section, term, days, start_time, end_time, capacity, instructor_id) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?)",
        offerings,    
    )
    conn.executemany(
        "INSERT INTO prerequisites (course_code, prereq_code) VALUES (?, ?)",
        prerequisites,
    )
    conn.executemany(
      "INSERT INTO student_schedules(user_id, offering_id, grade) VALUES (?, ?, ?)",
       student_schedules,
    )
    conn.commit()
    conn.close()

    yield flask_app

    db.DATABASE_PATH = old_db_path

@pytest.fixture
def client(app):
    with app.test_client() as c:
        yield c


TEST_PASSWORD = "password123"


@pytest.fixture
def login(client):
    def _login(email, password=TEST_PASSWORD):
      return client.post(
          "/auth/login",
       data ={"email":email,"password":password},
       follow_redirects=True
      )
    return _login