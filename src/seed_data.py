import os
import sys

# إضافة مجلد src لمسارات النظام
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from db import get_db_connection

def seed_database():
    conn = get_db_connection()
    cursor = conn.cursor()

    print("Cleaning existing course data...")
    cursor.execute("DELETE FROM prerequisites")
    cursor.execute("DELETE FROM offerings")
    cursor.execute("DELETE FROM courses")

    # 1. Insert Courses (Code, Name, Credits, Department)
    courses = [
        # Year 1 - Fall
        ('CSAI 100', 'Introduction to Computational Sciences and AI', 1, 'CSAI'),
        ('CSAI 101', 'Fundamentals of Programming and Computer Science', 2, 'CSAI'),
        ('CSAI 102', 'Digital Logic and Computer Architecture', 3, 'CSAI'),
        ('CSAI 252', 'Introduction to Computer Networks', 3, 'CSAI'),
        ('MATH 103', 'Calculus for Computational Sciences', 3, 'MATH'),
        ('ENGL 156', 'Technical English 1', 2, 'SCH'),
        ('SCH 163', 'Sustainability, Social and Ethical Issues in Computing', 2, 'SCH'),

        # Year 1 - Spring
        ('CSAI 151', 'Object-Oriented Programming', 3, 'CSAI'),
        ('SW 151', 'Computer Architecture and Organization', 3, 'CSAI'),
        ('MATH 104', 'Linear Algebra', 3, 'MATH'),
        ('PHYS 103', 'Physics 1', 3, 'PHYS'),
        ('ENGL 157', 'Technical English 2', 2, 'SCH'),
        ('GEN_ELEC_1', 'General Education Elective 1', 2, 'SCH'),

        # Year 2 - Fall
        ('CSAI 201', 'Data Structures', 3, 'CSAI'),
        ('CSAI 202', 'Introduction to Database Systems', 3, 'CSAI'),
        ('CSAI 203', 'Introduction to Software Engineering', 3, 'CSAI'),
        ('MATH 105', 'Probability and Statistics', 3, 'MATH'),
        ('PHYS 104', 'Physics 2', 3, 'PHYS'),
        ('SCH 261', 'Engineering Project Management', 2, 'SCH'),

        # Year 2 - Spring
        ('CSAI 204', 'Operating Systems', 3, 'CSAI'),
        ('CSAI 251', 'Algorithm Design and Analysis', 3, 'CSAI'),
        ('CSAI 253', 'Machine Learning', 3, 'CSAI'),
        ('SW 251', 'User Experience and Interaction Design', 3, 'CSAI'),
        ('MATH 205', 'Discrete Mathematics for Computational Sciences', 3, 'MATH'),
        ('SCH 264', 'Introduction to Entrepreneurship and Small Business Management', 2, 'SCH'),

        # Year 3 - Fall
        ('CSAI 301', 'Artificial Intelligence', 3, 'CSAI'),
        ('SW 301', 'Object-Oriented Analysis and Design', 3, 'CSAI'),
        ('SW 252', 'Embedded Systems', 3, 'CSAI'),
        ('SW 302', 'User Interface Development', 3, 'CSAI'),
        ('SWAPD 301', 'Software Systems Requirements Development', 3, 'CSAI'),
        ('GEN_ELEC_2', 'General Education Elective 2', 2, 'SCH'),

        # Year 3 - Spring
        ('CSAI 302', 'Advanced Database Systems', 3, 'CSAI'),
        ('SWAPD 352', 'Web Applications Development', 3, 'CSAI'),
        ('CSAI 351', 'Principles and Practices for Secure Computing', 3, 'CSAI'),
        ('SWAPD 351', 'Software Architecture and Design', 3, 'CSAI'),
        ('MATH 307', 'Numerical Methods', 3, 'MATH'),

        # Summer 4
        ('CSAI 399', 'Internship', 4, 'CSAI'),

        # Year 4 - Fall
        ('SW 401', 'Parallel and Distributed Computing', 3, 'CSAI'),
        ('SWAPD 402', 'Mobile Application Development', 3, 'CSAI'),
        ('SW 402', 'Software Project Management', 3, 'CSAI'),
        ('SWAPD 401', 'Software Testing, Validation, and Quality Assurance', 3, 'CSAI'),
        ('CSAI 498', 'Senior Project - Part 1', 1, 'CSAI'),
        ('APP_ELEC_1', 'Application Development Elective 1', 3, 'CSAI'),

        # Year 4 - Spring
        ('SWAPD 452', 'Enterprise Application Development', 3, 'CSAI'),
        ('SWAPD 453', 'IoT Applications Development', 3, 'CSAI'),
        ('APP_ELEC_2', 'Application Development Elective 2', 3, 'CSAI'),
        ('CSAI 499', 'Senior Project - Part 2', 3, 'CSAI'),
        ('GEN_ELEC_3', 'General Education Elective 3', 2, 'SCH')
    ]

    cursor.executemany(
        "INSERT INTO courses (code, name, credits, department) VALUES (?, ?, ?, ?)",
        courses
    )

    # 2. Insert Prerequisites (استخدام prereq_code بدلاً من prerequisite_code)
    prereqs = [
        # Year 1 -> Year 1 Spring
        ('CSAI 151', 'CSAI 101'), # Programming 1 -> OOP
        ('SW 151', 'CSAI 102'),   # Logic -> Arch
        ('ENGL 157', 'ENGL 156'), # English 1 -> English 2

        # Year 1 -> Year 2 Fall
        ('CSAI 201', 'CSAI 151'), # OOP -> Data Structures
        ('CSAI 202', 'CSAI 151'), # OOP -> DB Systems
        ('CSAI 203', 'CSAI 151'), # OOP -> Intro SE
        ('PHYS 104', 'PHYS 103'), # Physics 1 -> Physics 2

        # Year 2 -> Year 2 Spring
        ('CSAI 204', 'CSAI 201'), # DS -> OS
        ('CSAI 251', 'CSAI 201'), # DS -> Algo
        ('CSAI 253', 'CSAI 201'), # DS -> ML
        ('CSAI 253', 'MATH 105'), # Prob/Stat -> ML
        ('SW 251', 'CSAI 203'),   # Intro SE -> UX

        # Year 2 -> Year 3 Fall
        ('CSAI 301', 'CSAI 253'), # ML -> AI
        ('SW 301', 'CSAI 203'),   # Intro SE -> OOAD
        ('SW 252', 'SW 151'),     # Arch -> Embedded Systems
        ('SW 302', 'SW 251'),     # UX -> UI Dev
        ('SWAPD 301', 'CSAI 203'),# Intro SE -> Reqs Dev

        # Year 3 -> Year 3 Spring
        ('CSAI 302', 'CSAI 202'), # DB -> Adv DB
        ('SWAPD 352', 'SW 301'),  # OOAD -> Web Dev
        ('CSAI 351', 'CSAI 201'), # DS -> Security
        ('SWAPD 351', 'SWAPD 301'),# Reqs -> Arch & Design
        ('MATH 307', 'MATH 104'), # Linear Algebra -> Numerical Methods

        # Year 3 -> Year 4 Fall
        ('SW 401', 'CSAI 201'),   # DS -> Parallel
        ('SWAPD 402', 'SWAPD 352'),# Web Dev -> Mobile Dev
        ('SW 402', 'SWAPD 351'),  # Arch -> Project Mgmt
        ('SWAPD 401', 'SWAPD 301'),# Reqs -> Testing

        # Year 4 -> Year 4 Spring
        ('SWAPD 452', 'SWAPD 402'),# Mobile Dev -> Enterprise
        ('SWAPD 453', 'SWAPD 351'),# Arch -> IoT
        ('CSAI 499', 'CSAI 498')   # Senior 1 -> Senior 2
    ]

    try:
        cursor.executemany(
            "INSERT INTO prerequisites (course_code, prereq_code) VALUES (?, ?)",
            prereqs
        )
    except sqlite3.OperationalError:
        # تحوط في حالة كانت التسمية prerequisite_code
        cursor.executemany(
            "INSERT INTO prerequisites (course_code, prerequisite_code) VALUES (?, ?)",
            prereqs
        )

    # 3. Create Sample Offerings for testing
    offerings = [
        ('CSAI 101', 'S01', 'Fall 2026', 'Sun,Tue', '09:00', '10:30', 30),
        ('CSAI 101', 'S02', 'Fall 2026', 'Mon,Wed', '11:00', '12:30', 30),
        ('CSAI 201', 'S01', 'Fall 2026', 'Sun,Tue', '11:00', '12:30', 25),
        ('MATH 103', 'S01', 'Fall 2026', 'Mon,Wed', '09:00', '10:30', 40),
        ('ENGL 156', 'S01', 'Fall 2026', 'Thu', '09:00', '11:00', 25),
        ('SCH 163', 'S01', 'Fall 2026', 'Thu', '11:30', '13:30', 35),
        ('CSAI 151', 'S01', 'Spring 2026', 'Sun,Tue', '13:00', '14:30', 30)
    ]

    cursor.executemany(
        "INSERT INTO offerings (course_code, section, term, days, start_time, end_time, capacity) VALUES (?, ?, ?, ?, ?, ?, ?)",
        offerings
    )

    conn.commit()
    conn.close()
    print("Database seeded successfully with Software Development (APD) Plan!")

if __name__ == '__main__':
    seed_database()