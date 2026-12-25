# Academic Course & Schedule Planner

A web-based academic planning system built with Python (Flask). The system follows the Model-View-Controller (MVC) architectural pattern combined with the Repository, Singleton, and Strategy design patterns, using SQLite as its database.

This project was developed for the CSAI 203 - Introduction to Software Engineering course (Fall 2026).

## Team Members
- Abdelrhman Ahmed Badrawy (202401576)
- Rowida Sayed (202402291)
- Omar Assem (202505920)
- Mariam Samir (2025050619)

## Features Implemented
- **Authentication**: Registration (with admin approval workflow), Login, Logout, Forgot/Reset Password.
- **Admin Module (FR-17, FR-18, FR-19)**: Course Management, Course Offerings, Prerequisites (with cycle prevention), and Account Management.
- **Student Module**: Course search, registering for sections (with prerequisite checks), generating conflict-free timetables, and calculating GPA.
- **Instructor Module**: Viewing assigned courses, viewing enrolled students, and entering/updating grades.

## Architecture & Design Patterns (Bonus)
- **Flask App Factory & Blueprints**: Modular application configuration and routing.
- **Repository Pattern (PR #10)**: Data access logic decoupled from models across `Instructor`, `User`, `Admin`, and `Student` modules (`src/repositories/`).
- **Singleton Pattern (PR #11)**: `DatabaseManager` in `src/db.py` ensures a single database manager instance across the application.
- **Strategy Pattern (PR #11)**: Pluggable timetable generation algorithms (`BacktrackingStrategy` and `CompactScheduleStrategy`) in `src/models/timetable_generator.py`.

## Technology Stack
- **Backend**: Python 3, Flask (Blueprints, App Factory)
- **Database**: SQLite 3
- **Frontend**: Jinja2 Templates, Bootstrap 5
- **Security**: Flask-WTF (CSRF Protection), Werkzeug (Password Hashing)
- **Testing**: pytest (`59` passing tests)

## Directory Structure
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
│   ├── repositories/
│   └── views/
└── tests/
    ├── test_admin.py
    ├── test_admin_routes.py
    ├── test_app_and_auth.py
    ├── test_auth.py
    ├── test_instructor.py
    ├── test_patterns.py
    └── test_student.py
```

## Running Tests
```powershell
python -m pytest -v
```
