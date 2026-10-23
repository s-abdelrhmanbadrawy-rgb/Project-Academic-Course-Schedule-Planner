# Project-Academic-Course-Schedule-Planner


# Academic Course Schedule Planner - Admin Module

A Flask-based web application for managing academic courses, sections, schedules, and prerequisite rule sets.

## Features
- **FR-17 Course Management:** Full CRUD operations with whole-number credit enforcement and duplicate/deletion protections.
- **FR-18 Course Offerings:** Section and schedule management with strict time-slot (`start_time < end_time`) and non-negative capacity validations.
- **FR-19 Prerequisite Rules:** Dependency mapping with automated Graph Search (BFS) cycle prevention for direct and chained loops.
- **Security:** Administrative route access control via `@admin_required` decorator and POST-based state modifications.

## Setup & Running Locally

1. **Activate Virtual Environment:**
   ```bash
   # Windows (PowerShell)
   .\.venv\Scripts\Activate.ps1