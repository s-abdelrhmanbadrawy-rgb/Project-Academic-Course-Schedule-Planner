import collections
from db import get_db_connection

# Stub function to integrate with Timetable Module (FR-11)
def is_offering_in_any_timetable(offering_id):
    # Stub function returning False until full Timetable database integration
    return False


class CourseModel:
    @staticmethod
    def _validate_course_fields(name, credits):
        name = (name or "").strip()
        if not name:
            return False, "Course name is required.", None

        try:
            credits = int(credits)
        except (TypeError, ValueError):
            return False, "Credits must be a valid whole number.", None

        if credits < 1:
            return False, "Credits must be at least 1.", None

        return True, "", credits

    @staticmethod
    def get_all_courses():
        conn = get_db_connection()
        courses = conn.execute("SELECT * FROM courses").fetchall()
        conn.close()
        return [dict(c) for c in courses]

    @staticmethod
    def get_course_by_code(code):
        code = (code or "").strip().upper()
        conn = get_db_connection()
        course = conn.execute("SELECT * FROM courses WHERE code = ?", (code,)).fetchone()
        conn.close()
        return dict(course) if course else None

    @staticmethod
    def add_course(code, name, credits, department):
        code = (code or "").strip().upper()
        department = (department or "").strip()

        if not code:
            return False, "Course code is required."

        is_valid, msg, parsed_credits = CourseModel._validate_course_fields(name, credits)
        if not is_valid:
            return False, msg

        conn = get_db_connection()
        existing = conn.execute("SELECT code FROM courses WHERE code = ?", (code,)).fetchone()
        if existing:
            conn.close()
            return False, "Course code already exists!"

        conn.execute(
            "INSERT INTO courses (code, name, credits, department) VALUES (?, ?, ?, ?)",
            (code, (name or "").strip(), parsed_credits, department)
        )
        conn.commit()
        conn.close()
        return True, "Course added successfully!"

    @staticmethod
    def update_course(code, name, credits, department):
        code = (code or "").strip().upper()
        department = (department or "").strip()

        conn = get_db_connection()
        course = conn.execute("SELECT code FROM courses WHERE code = ?", (code,)).fetchone()
        if not course:
            conn.close()
            return False, "Course not found."

        is_valid, msg, parsed_credits = CourseModel._validate_course_fields(name, credits)
        if not is_valid:
            conn.close()
            return False, msg

        conn.execute(
            "UPDATE courses SET name = ?, credits = ?, department = ? WHERE code = ?",
            ((name or "").strip(), parsed_credits, department, code)
        )
        conn.commit()
        conn.close()
        return True, "Course updated successfully!"

    @staticmethod
    def delete_course(code):
        code = (code or "").strip().upper()
        conn = get_db_connection()

        offering = conn.execute("SELECT id FROM offerings WHERE course_code = ?", (code,)).fetchone()
        if offering:
            conn.close()
            return False, f"Cannot delete course {code} because it has existing course offerings."

        prereq = conn.execute(
            "SELECT course_code FROM prerequisites WHERE course_code = ? OR prereq_code = ?", 
            (code, code)
        ).fetchone()
        if prereq:
            conn.close()
            return False, f"Cannot delete course {code} because it is referenced in prerequisites."

        conn.execute("DELETE FROM courses WHERE code = ?", (code,))
        conn.commit()
        conn.close()
        return True, "Course deleted successfully!"


class OfferingModel:
    @staticmethod
    def get_all_offerings():
        conn = get_db_connection()
        offerings = conn.execute("""
            SELECT o.*, c.name as course_name 
            FROM offerings o
            LEFT JOIN courses c ON o.course_code = c.code
        """).fetchall()
        conn.close()
        return [dict(o) for o in offerings]

    @staticmethod
    def get_offering_by_id(offering_id):
        try:
            offering_id = int(offering_id)
        except (TypeError, ValueError):
            return None

        conn = get_db_connection()
        offering = conn.execute("SELECT * FROM offerings WHERE id = ?", (offering_id,)).fetchone()
        conn.close()
        return dict(offering) if offering else None

    @staticmethod
    def _validate_offering_fields(course_code, section, term, days, start_time, end_time, capacity):
        course_code = (course_code or "").strip().upper()
        section = (section or "").strip()
        term = (term or "").strip()
        days = (days or "").strip()
        start_time = (start_time or "").strip()
        end_time = (end_time or "").strip()

        if not course_code or not section or not term or not days or not start_time or not end_time:
            return False, "All fields (Course, Section, Term, Days, Start Time, End Time) are required.", None

        conn = get_db_connection()
        course = conn.execute("SELECT code FROM courses WHERE code = ?", (course_code,)).fetchone()
        conn.close()

        if not course:
            return False, "Selected course does not exist.", None

        if start_time >= end_time:
            return False, "Start time must be strictly earlier than end time.", None

        try:
            capacity = int(capacity)
        except (TypeError, ValueError):
            return False, "Capacity must be a valid whole number.", None

        if capacity < 0:
            return False, "Capacity cannot be negative.", None

        return True, "", capacity

    @staticmethod
    def add_offering(course_code, section, term, days, start_time, end_time, capacity):
        is_valid, msg, parsed_capacity = OfferingModel._validate_offering_fields(
            course_code, section, term, days, start_time, end_time, capacity
        )
        if not is_valid:
            return False, msg

        conn = get_db_connection()
        conn.execute(
            """INSERT INTO offerings (course_code, section, term, days, start_time, end_time, capacity)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            ((course_code or "").strip().upper(), (section or "").strip(), (term or "").strip(),
             (days or "").strip(), (start_time or "").strip(), (end_time or "").strip(), parsed_capacity)
        )
        conn.commit()
        conn.close()
        return True, "Offering added successfully!"

    @staticmethod
    def update_offering(offering_id, section, term, days, start_time, end_time, capacity):
        offering = OfferingModel.get_offering_by_id(offering_id)
        if not offering:
            return False, "Offering not found."

        is_valid, msg, parsed_capacity = OfferingModel._validate_offering_fields(
            offering['course_code'], section, term, days, start_time, end_time, capacity
        )
        if not is_valid:
            return False, msg

        conn = get_db_connection()
        conn.execute(
            """UPDATE offerings 
               SET section = ?, term = ?, days = ?, start_time = ?, end_time = ?, capacity = ? 
               WHERE id = ?""",
            ((section or "").strip(), (term or "").strip(), (days or "").strip(),
             (start_time or "").strip(), (end_time or "").strip(), parsed_capacity, int(offering_id))
        )
        conn.commit()
        conn.close()
        return True, "Offering updated successfully!"

    @staticmethod
    def delete_offering(offering_id):
        try:
            offering_id = int(offering_id)
        except (TypeError, ValueError):
            return False, "Invalid Offering ID."

        if is_offering_in_any_timetable(offering_id):
            return False, "Cannot delete offering because it is currently part of a saved timetable."

        conn = get_db_connection()
        offering = conn.execute("SELECT id FROM offerings WHERE id = ?", (offering_id,)).fetchone()
        if not offering:
            conn.close()
            return False, "Offering not found."

        conn.execute("DELETE FROM offerings WHERE id = ?", (offering_id,))
        conn.commit()
        conn.close()
        return True, "Offering deleted successfully!"


class PrerequisiteModel:
    @staticmethod
    def get_all_prerequisites():
        conn = get_db_connection()
        prereqs = conn.execute("SELECT * FROM prerequisites").fetchall()
        conn.close()
        return [dict(p) for p in prereqs]

    @staticmethod
    def get_prerequisite_by_id(prereq_id):
        try:
            prereq_id = int(prereq_id)
        except (TypeError, ValueError):
            return None

        conn = get_db_connection()
        prereq = conn.execute("SELECT * FROM prerequisites WHERE id = ?", (prereq_id,)).fetchone()
        conn.close()
        return dict(prereq) if prereq else None

    @staticmethod
    def _has_circular_dependency(course_code, prereq_code, ignore_id=None, conn=None):
        should_close = False
        if conn is None:
            conn = get_db_connection()
            should_close = True

        queue = collections.deque([prereq_code])
        visited = {prereq_code}

        while queue:
            curr = queue.popleft()
            if curr == course_code:
                if should_close:
                    conn.close()
                return True

            if ignore_id is not None:
                rows = conn.execute(
                    "SELECT prereq_code FROM prerequisites WHERE course_code = ? AND id != ?", 
                    (curr, ignore_id)
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT prereq_code FROM prerequisites WHERE course_code = ?", 
                    (curr,)
                ).fetchall()

            for row in rows:
                next_p = row['prereq_code']
                if next_p not in visited:
                    visited.add(next_p)
                    queue.append(next_p)

        if should_close:
            conn.close()
        return False

    @staticmethod
    def add_prerequisite(course_code, prereq_code):
        course_code = (course_code or "").strip().upper()
        prereq_code = (prereq_code or "").strip().upper()

        if not course_code or not prereq_code:
            return False, "Both Course and Prerequisite Course are required."

        conn = get_db_connection()
        c1 = conn.execute("SELECT code FROM courses WHERE code = ?", (course_code,)).fetchone()
        c2 = conn.execute("SELECT code FROM courses WHERE code = ?", (prereq_code,)).fetchone()

        if not c1 or not c2:
            conn.close()
            return False, "One or both selected courses do not exist."

        if course_code == prereq_code:
            conn.close()
            return False, "A course cannot be a prerequisite of itself!"

        existing = conn.execute(
            "SELECT id FROM prerequisites WHERE course_code = ? AND prereq_code = ?",
            (course_code, prereq_code)
        ).fetchone()
        if existing:
            conn.close()
            return False, "This prerequisite relation already exists!"

        if PrerequisiteModel._has_circular_dependency(course_code, prereq_code, conn=conn):
            conn.close()
            return False, f"Cannot add dependency! Doing so creates a circular loop ({course_code} -> {prereq_code})."

        conn.execute(
            "INSERT INTO prerequisites (course_code, prereq_code) VALUES (?, ?)",
            (course_code, prereq_code)
        )
        conn.commit()
        conn.close()
        return True, "Prerequisite added successfully!"

    @staticmethod
    def update_prerequisite(prereq_id, new_prereq_code):
        prereq_item = PrerequisiteModel.get_prerequisite_by_id(prereq_id)
        if not prereq_item:
            return False, "Prerequisite relation not found."

        new_prereq_code = (new_prereq_code or "").strip().upper()
        course_code = prereq_item['course_code']

        if not new_prereq_code:
            return False, "Prerequisite course is required."

        conn = get_db_connection()
        prereq_exists = conn.execute("SELECT code FROM courses WHERE code = ?", (new_prereq_code,)).fetchone()
        if not prereq_exists:
            conn.close()
            return False, "Selected prerequisite course does not exist."

        if course_code == new_prereq_code:
            conn.close()
            return False, "A course cannot be a prerequisite of itself!"

        existing = conn.execute(
            "SELECT id FROM prerequisites WHERE id != ? AND course_code = ? AND prereq_code = ?",
            (int(prereq_id), course_code, new_prereq_code)
        ).fetchone()
        if existing:
            conn.close()
            return False, "This prerequisite relation already exists!"

        if PrerequisiteModel._has_circular_dependency(course_code, new_prereq_code, ignore_id=int(prereq_id), conn=conn):
            conn.close()
            return False, f"Cannot update dependency! Doing so creates a circular loop ({course_code} -> {new_prereq_code})."

        conn.execute(
            "UPDATE prerequisites SET prereq_code = ? WHERE id = ?",
            (new_prereq_code, int(prereq_id))
        )
        conn.commit()
        conn.close()
        return True, "Prerequisite relation updated successfully!"

    @staticmethod
    def delete_prerequisite(prereq_id):
        try:
            prereq_id = int(prereq_id)
        except (TypeError, ValueError):
            return False, "Invalid Prerequisite ID."

        conn = get_db_connection()
        conn.execute("DELETE FROM prerequisites WHERE id = ?", (prereq_id,))
        conn.commit()
        conn.close()
        return True, "Prerequisite deleted successfully!"