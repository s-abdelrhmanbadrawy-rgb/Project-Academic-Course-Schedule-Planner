# Academic Course & Schedule Planner

A web-based academic planning system built with Python (Flask). The system follows the Model-View-Controller (MVC) architectural pattern and uses SQLite as its database.

This project was developed for the CSAI 203 - Introduction to Software Engineering course (Fall 2026).

## Team Members
- Abdelrhman Ahmed Badrawy (202401576)
- Rowida Sayed (202402291)
- Omar Assem (202505920)
- Mariam Samir (202505619)

## Features Implemented (Phase 4)
- Authentication: Registration (with admin approval workflow), Login, Logout, Forgot/Reset Password.
- Admin Module (FR-17, FR-18, FR-19): Course Management, Course Offerings, Prerequisites (with cycle prevention), and Account Management.
- Student Module: Course search, registering for sections (with prerequisite checks), generating conflict-free timetables, and calculating GPA.
- Instructor Module: Viewing assigned courses, viewing enrolled students, and entering/updating grades.

## Technology Stack
- Backend: Python 3, Flask (Blueprints)
- Database: SQLite 3
- Frontend: Jinja2 Templates, Bootstrap 5
- Security: Flask-WTF (CSRF Protection), Werkzeug (Password Hashing)
- Testing: pytest

## MVC Directory Structure
```text
Project-Academic-Course-Schedule-Planner/
├── src/
│   ├── app.py
│   ├── config.py
│   ├── db.py
│   ├── schema.sql
│   ├── init_db.py
│   ├── seed_data.py
│   ├── controllers/
│   ├── models/
│   └── views/
└── tests/
    ├── test_admin.py
    └── test_auth.py