# Admin Feature Module Documentation (FR-17, FR-18, FR-19)

## Overview
The Admin Feature Module provides full administrative controls for managing courses, offerings, and prerequisite dependencies.

## Architecture & Responsibilities (MVC Design)
- **Model (`src/models/admin_models.py`):**
  - Data validation logic (credits >= 1, non-negative capacity, start_time < end_time).
  - Business rules enforcement (FK referential integrity protection).
  - Graph Traversal Loop Detection (BFS) preventing circular prerequisite dependencies.
  - Encapsulates data management to minimize controller adjustments during upcoming SQLite database integration.
- **Controller (`src/controllers/admin_routes.py`):**
  - Endpoint definitions under `/admin/` blueprint including CRUD routes (Add, Edit/Update, Delete).
  - Request processing, parameter extraction, and authorization checking via `@admin_required`.
- **View (`src/views/admin/`):**
  - Responsive Bootstrap 5 HTML views rendering flash alerts and forms (`courses.html`, `edit_course.html`, `offerings.html`, `edit_offering.html`, `prerequisites.html`).

## Feature Scope & Validation Rules
1. **FR-17 (Courses):** Full CRUD support including course editing (`edit_course.html`). Credits must be integers >= 1; duplicate codes are blocked; courses referenced in offerings/prerequisites cannot be deleted.
2. **FR-18 (Offerings):** Full CRUD support including section editing (`edit_offering.html`). Days, start time, and end time are validated such that `start_time < end_time`. Capacity cannot be negative.
3. **FR-19 (Prerequisites):** Supports creation and deletion of rule mappings. Direct inline editing is omitted by design (deletion + re-creation pattern) to enforce BFS graph cycle validation upon every link creation.

## Security & HTTP Method Enforcement
- State-modifying requests (deletions and updates) enforce POST requests to prevent accidental or GET-based execution via external links/prefetching.
- Production readiness recommendation: Integrate `Flask-WTF` for active CSRF token validation across all HTML forms.