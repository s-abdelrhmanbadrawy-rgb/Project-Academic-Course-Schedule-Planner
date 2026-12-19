# Software Design Document - v2.0
**Project:** Academic Course Schedule Planner  
**Architecture:** Flask MVC + Repository Pattern + Strategy Pattern  

## 1. Architectural Changes Summary
The v2.0 evolution preserves the existing MVC separation without modifying the database schema, keeping all additions backward-compatible.

### 1.1 Controller Layer (src/controllers/student/routes.py)
- **FR-21:** Updated generate_timetable() to instantiate CompactScheduleStrategy or BacktrackingStrategy based on equest.form.get('strategy').
- **FR-22:** Added export_schedule() using Python's built-in csv and io.StringIO streaming a 	ext/csv Response.
- **FR-23:** Added export_schedule_ics() generating a VCALENDAR payload with VEVENT entries returned as 	ext/calendar.
- **FR-24:** Added schedule_summary() computing credit totals, unique active days, and workload classification via jsonify.
- **FR-25:** Added check_schedule_conflicts() reusing StudentCourseModel.get_offerings_by_ids and StudentCourseModel.check_time_conflicts.

### 1.2 View Layer (src/views/student/)
- **courses.html:** Added <select name="strategy"> adjacent to the **Generate timetables** button.
- **schedule.html:** Added **Export CSV** and **Export iCal** action buttons adjacent to **Print Schedule**.

### 1.3 Strategy Pattern Integration (src/models/timetable_generator.py)
- TimetableGenerator.generate_schedules(chosen_offerings, strategy=...) decouples the scheduling algorithm from the controller route.

## 2. API Endpoints Summary
| FR | Method | Route | Response Type |
|----|--------|-------|---------------|
| FR-21 | POST | /student/generate-timetable | HTML (	imetable.html) |
| FR-22 | GET | /student/schedule/export | 	ext/csv |
| FR-23 | GET | /student/schedule/export-ics | 	ext/calendar |
| FR-24 | GET | /student/schedule/summary | pplication/json |
| FR-25 | POST | /student/schedule/check-conflicts | pplication/json |

## 3. Testing Strategy
- New test suite: 	ests/test_evolution_v2.py
- Mocked model dependencies to isolate controller/view/API behavior.
- Executed via python -m pytest (64 passed, 0 failed).
