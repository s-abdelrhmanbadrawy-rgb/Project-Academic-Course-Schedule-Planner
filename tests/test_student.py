import pytest

@pytest.fixture
def s1(client, login):
    login("student1@zewailcity.edu.eg")
    return client

def reg(c, *ids, term="FALL"):
    return c.post("/student/register-courses", data={"offering_ids": list(ids), "term": term}, follow_redirects=True).data

def test_search_filters(s1):
    assert b"CSAI 102" in s1.get("/student/courses?q=data").data
    r = s1.get("/student/courses?dept=CSAI").data
    assert b"PHYS 101" not in r and b"CSAI 102" in r
    r = s1.get("/student/courses?day=Thu").data
    assert b"MATH 201" in r and b"CSAI 102" not in r
    assert b"CSAI 101" in s1.get("/student/courses?term=spring").data

def test_register_and_schedule(s1):
    assert b"Schedule saved" in reg(s1, "4", "6")
    page = s1.get("/student/schedule").data
    assert b"CSAI 102" in page and b"Total credits: 6" in page

def test_registration_rules(s1):
    assert b"Time conflict" in reg(s1, "4", "8")
    assert b"same course" in reg(s1, "4", "5")
    assert b"already passed" in reg(s1, "10")
    assert b"do not exist" in reg(s1, "999")
    assert b"at least one course section" in reg(s1)
    assert b"Schedule saved" in reg(s1, "5")
    assert b"conflicts with CSAI 102 already in your schedule" in reg(s1, "8")
    assert b"already in your schedule" in reg(s1, "4")

def test_missing_prerequisite(client, login):
    login("student2@zewailcity.edu.eg")
    assert b"Missing prerequisite(s) for MATH 201: MATH 101" in reg(client, "6")

def test_capacity(app, client, login):
    login("student1@zewailcity.edu.eg"); assert b"Schedule saved" in reg(client, "5")
    client.get("/auth/logout"); login("student2@zewailcity.edu.eg"); assert b"Schedule saved" in reg(client, "5")
    import sqlite3
    c = sqlite3.connect(app.config["DATABASE_PATH"])
    c.execute("INSERT INTO users(full_name,email,university_id,password_hash,role,status) SELECT 'Third','t@x.com','3',password_hash,'student','active' FROM users WHERE id=4")
    c.execute("INSERT INTO student_schedules(user_id,offering_id,grade) VALUES(6,1,'B')"); c.commit(); c.close()
    client.get("/auth/logout"); login("t@x.com"); assert b"is full" in reg(client, "5")

def test_credit_limit_depends_on_gpa(app, client, login):
    import sqlite3
    login("student2@zewailcity.edu.eg")
    c = sqlite3.connect(app.config["DATABASE_PATH"])
    c.execute("UPDATE courses SET credits=8 WHERE code='PHYS 101'"); c.commit()
    assert b"Schedule saved" in reg(client, "4", "9", "11")
    client.post("/student/drop-course", data={"offering_id": 4}, follow_redirects=True)
    client.post("/student/drop-course", data={"offering_id": 9}, follow_redirects=True)
    client.post("/student/drop-course", data={"offering_id": 11}, follow_redirects=True)
    c.execute("DELETE FROM student_schedules WHERE user_id=5 AND offering_id IN (4,9,11)")
    c.execute("UPDATE student_schedules SET grade='D' WHERE user_id=5"); c.commit(); c.close()
    assert b"Credit limit exceeded" in reg(client, "4", "9", "11")

def test_timetable_generation_and_save(s1):
    r = s1.post("/student/generate-timetable", data={"offering_ids": ["4", "5", "8", "9"], "term": "FALL"}).data
    assert b"Option 1" in r and b"Save this schedule" in r
    assert b"No conflict-free" in s1.post("/student/generate-timetable", data={"offering_ids": ["4", "8"], "term": "FALL"}).data
    r = s1.post("/student/save-schedule", data={"offering_ids": ["4", "9"], "term": "FALL"}, follow_redirects=True).data
    assert b"Schedule saved" in r
    assert b"No schedule selected" in s1.post("/student/save-schedule", data={"term": "FALL"}, follow_redirects=True).data

def test_drop_course(s1):
    reg(s1, "4")
    assert b"Course dropped" in s1.post("/student/drop-course", data={"offering_id": 4}, follow_redirects=True).data
    assert b"not found in your schedule" in s1.post("/student/drop-course", data={"offering_id": 4}, follow_redirects=True).data
    assert b"cannot be dropped" in s1.post("/student/drop-course", data={"offering_id": 1}, follow_redirects=True).data
    assert b"Invalid course" in s1.post("/student/drop-course", data={"offering_id": "abc"}, follow_redirects=True).data

def test_grades_gpa_and_course_info(s1):
    r = s1.get("/student/grades?term=spring").data
    assert b"Cumulative GPA:</b> 3.66" in r and b"Spring GPA:</b> 3.66" in r
    assert b"Fall GPA:</b> N/A" in s1.get("/student/grades?term=fall").data
    assert b"CSAI 101" in s1.get("/student/course-info/1").data
    assert b"not found in your schedule" in s1.get("/student/course-info/4", follow_redirects=True).data