# Software Requirements Specification (SRS) - v2.0
**Project:** Academic Course Schedule Planner  
**Branch:** bonus/requirements-evolution-v2  
**Date:** December 2026  

## 1. Purpose of Evolution (v2.0)
This document extends the baseline SRS by introducing 5 new Functional Requirements (FR-21 through FR-25) focused on scheduling flexibility, data interoperability (CSV/iCal), workload analytics, and real-time conflict validation.

## 2. New Functional Requirements

### FR-21: Timetable Generation Strategy Selection
- **Description:** Students shall be able to select between multiple timetable generation algorithms directly from the course search interface.
- **Options:** Standard (BacktrackingStrategy) and Compact (CompactScheduleStrategy - minimizes active days on campus).
- **Endpoint:** POST /student/generate-timetable (accepts strategy form parameter).
- **UI:** Dropdown selector in src/views/student/courses.html.

### FR-22: Export Schedule to CSV
- **Description:** Students shall be able to download their saved term schedule as a .csv file.
- **Fields Included:** Course Code, Title, Credits, Days, Start Time, End Time, Term.
- **Endpoint:** GET /student/schedule/export?term=<TERM>
- **UI:** "Export CSV" button in src/views/student/schedule.html.

### FR-23: Export Schedule to iCalendar (.ics)
- **Description:** Students shall be able to export their saved schedule in RFC 5545 iCalendar (.ics) format for import into Google Calendar, Outlook, or Apple Calendar.
- **Endpoint:** GET /student/schedule/export-ics?term=<TERM>
- **UI:** "Export iCal" button in src/views/student/schedule.html.

### FR-24: Weekly Workload & Credit Summary API
- **Description:** The system shall provide a JSON API summarizing a student's registered workload for a given term.
- **Response Fields:** 	erm, course_count, 	otal_credits, ctive_days_count, ctive_days, workload_status (Light, Normal, Heavy).
- **Endpoint:** GET /student/schedule/summary?term=<TERM>

### FR-25: Automated Schedule Conflict Check API
- **Description:** The system shall provide a JSON endpoint to validate whether a list of selected course offerings contains any time conflicts before registration.
- **Request:** POST /student/schedule/check-conflicts with offering_ids (form or JSON).
- **Response Fields:** has_conflict, message, checked_count.

## 3. Verification & Traceability
All 5 new requirements are covered by automated unit tests in 	ests/test_evolution_v2.py (64/64 tests passing overall).
