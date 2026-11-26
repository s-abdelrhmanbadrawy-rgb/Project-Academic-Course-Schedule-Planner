import collections
from datetime import datetime
from db import get_db_connection

VALID_DAYS = {"Sat", "Sun", "Mon", "Tue", "Wed", "Thu", "Fri"}

def is_offering_in_any_timetable(offering_id):
    return False


def _ensure_instructor_column():
    """تأكيد وجود عمود instructor_id وإغلاق الاتصال فوراً"""
    conn = get_db_connection()
    try:
        conn.execute("ALTER TABLE offerings ADD COLUMN instructor_id INTEGER")
        conn.commit()
    except Exception:
        pass
    finally:
        conn.close()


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
        try:
            courses = conn.execute("SELECT * FROM courses").fetchall()
            return [dict(c) for c in courses]
        finally:
            conn.close()

    @staticmethod
    def get_unoffered_courses():
        """جلب الكورسات التي لم يتم إنشاء Offering لها بعد فقط لتسهيل عمل الأدمن"""
        conn = get_db_connection()
        try:
            query = """
                SELECT * FROM courses 
                WHERE code NOT IN (SELECT DISTINCT course_code FROM offerings)
                ORDER BY code
            """
            courses = conn.execute(query).fetchall()
            return [dict(c) for c in courses]
        finally:
            conn.close()

    @staticmethod
    def get_course_by_code(code):
        code = (code or "").strip().upper()
        conn = get_db_connection()
        try:
            course = conn.execute("SELECT * FROM courses WHERE code = ?", (code,)).fetchone()
            return dict(course) if course else None
        finally:
            conn.close()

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
        try:
            existing = conn.execute("SELECT code FROM courses WHERE code = ?", (code,)).fetchone()
            if existing:
                return False, "Course code already exists!"

            conn.execute(
                "INSERT INTO courses (code, name, credits, department) VALUES (?, ?, ?, ?)",
                (code, (name or "").strip(), parsed_credits, department)
            )
            conn.commit()
            return True, "Course added successfully!"
        finally:
            conn.close()

    @staticmethod
    def update_course(code, name, credits, department):
        code = (code or "").strip().upper()
        department = (department or "").strip()

        conn = get_db_connection()
        try:
            course = conn.execute("SELECT code FROM courses WHERE code = ?", (code,)).fetchone()
            if not course:
                return False, "Course not found."

            is_valid, msg, parsed_credits = CourseModel._validate_course_fields(name, credits)
            if not is_valid:
                return False, msg

            conn.execute(
                "UPDATE courses SET name = ?, credits = ?, department = ? WHERE code = ?",
                ((name or "").strip(), parsed_credits, department, code)
            )
            conn.commit()
            return True, "Course updated successfully!"
        finally:
            conn.close()

    @staticmethod
    def delete_course(code):
        code = (code or "").strip().upper()
        conn = get_db_connection()
        try:
            offering = conn.execute("SELECT id FROM offerings WHERE course_code = ?", (code,)).fetchone()
            if offering:
                return False, f"Cannot delete course {code} because it has existing course offerings."

            prereq = conn.execute(
                "SELECT course_code FROM prerequisites WHERE course_code = ? OR prereq_code = ?", 
                (code, code)
            ).fetchone()
            if prereq:
                return False, f"Cannot delete course {code} because it is referenced in prerequisites."

            conn.execute("DELETE FROM courses WHERE code = ?", (code,))
            conn.commit()
            return True, "Course deleted successfully!"
        finally:
            conn.close()


class OfferingModel:
    @staticmethod
    def get_all_offerings():
        _ensure_instructor_column()
        conn = get_db_connection()
        try:
            offerings = conn.execute("""
                SELECT o.*, c.name as course_name, u.full_name as instructor_name 
                FROM offerings o
                LEFT JOIN courses c ON o.course_code = c.code
                LEFT JOIN users u ON o.instructor_id = u.id
            """).fetchall()
            return [dict(o) for o in offerings]
        finally:
            conn.close()

    @staticmethod
    def get_offering_by_id(offering_id):
        _ensure_instructor_column()
        try:
            offering_id = int(offering_id)
        except (TypeError, ValueError):
            return None

        conn = get_db_connection()
        try:
            offering = conn.execute("SELECT * FROM offerings WHERE id = ?", (offering_id,)).fetchone()
            return dict(offering) if offering else None
        finally:
            conn.close()

    @staticmethod
    def _validate_offering_fields(course_code, section, term, days, start_time, end_time, capacity):
        course_code = (course_code or "").strip().upper()
        section = (section or "").strip()
        term = (term or "").strip()
        days_str = (days or "").strip()
        start_time = (start_time or "").strip()
        end_time = (end_time or "").strip()

        if not course_code or not section or not term or not days_str or not start_time or not end_time:
            return False, "All fields (Course, Section, Term, Days, Start Time, End Time) are required.", None, None

        day_list = [d.strip().capitalize() for d in days_str.split(",") if d.strip()]
        if not day_list:
            return False, "Days field cannot be empty.", None, None

        if len(day_list) != len(set(day_list)):
            return False, "Duplicate days are not allowed.", None, None

        for d in day_list:
            if d not in VALID_DAYS:
                return False, f"Invalid day '{d}'. Allowed days: Sat, Sun, Mon, Tue, Wed, Thu, Fri.", None, None

        normalized_days = ",".join(day_list)

        try:
            t_start = datetime.strptime(start_time, "%H:%M").time()
            t_end = datetime.strptime(end_time, "%H:%M").time()
        except ValueError:
            return False, "Invalid time format. Must be HH:MM in 24-hour format (e.g. 09:30, 14:00).", None, None

        if t_start >= t_end:
            return False, "Start time must be strictly earlier than end time.", None, None

        conn = get_db_connection()
        try:
            course = conn.execute("SELECT code FROM courses WHERE code = ?", (course_code,)).fetchone()
            if not course:
                return False, "Selected course does not exist.", None, None
        finally:
            conn.close()

        try:
            capacity = int(capacity)
        except (TypeError, ValueError):
            return False, "Capacity must be a valid whole number.", None, None

        if capacity < 0:
            return False, "Capacity cannot be negative.", None, None

        return True, "", capacity, normalized_days

    @staticmethod
    def _check_instructor_conflict(conn, instructor_id, term, normalized_days, start_time, end_time, exclude_offering_id=None):
        """التحقق من عدم وجود تعارض في جدول الدكتور (نفس اليوم ووقت متقاطع في نفس الترم)"""
        if not instructor_id:
            return None

        if exclude_offering_id is not None:
            existing_offerings = conn.execute("""
                SELECT o.course_code, o.section, o.days, o.start_time, o.end_time, u.full_name
                FROM offerings o
                JOIN users u ON o.instructor_id = u.id
                WHERE o.instructor_id = ? AND UPPER(o.term) = ? AND o.id != ?
            """, (instructor_id, term, int(exclude_offering_id))).fetchall()
        else:
            existing_offerings = conn.execute("""
                SELECT o.course_code, o.section, o.days, o.start_time, o.end_time, u.full_name
                FROM offerings o
                JOIN users u ON o.instructor_id = u.id
                WHERE o.instructor_id = ? AND UPPER(o.term) = ?
            """, (instructor_id, term)).fetchall()

        new_days = set(normalized_days.split(","))
        new_start = datetime.strptime(start_time.strip(), "%H:%M").time()
        new_end = datetime.strptime(end_time.strip(), "%H:%M").time()

        for row in existing_offerings:
            existing_days = set(d.strip().capitalize() for d in row['days'].split(","))
            if new_days & existing_days:
                ex_start = datetime.strptime(row['start_time'].strip(), "%H:%M").time()
                ex_end = datetime.strptime(row['end_time'].strip(), "%H:%M").time()
                if new_start < ex_end and ex_start < new_end:
                    return (
                        f"Schedule conflict: Dr. {row['full_name']} is already assigned to "
                        f"{row['course_code']} (Section {row['section']}) on {row['days']} "
                        f"from {row['start_time']} to {row['end_time']}."
                    )
        return None

    @staticmethod
    def add_offering(course_code, section, term, days, start_time, end_time, capacity, instructor_id=None):
        _ensure_instructor_column()
        course_code = (course_code or "").strip().upper()
        section = (section or "").strip()
        term = (term or "").strip().upper()

        is_valid, msg, parsed_capacity, normalized_days = OfferingModel._validate_offering_fields(
            course_code, section, term, days, start_time, end_time, capacity
        )
        if not is_valid:
            return False, msg

        parsed_instructor = int(instructor_id) if instructor_id and str(instructor_id).isdigit() else None

        conn = get_db_connection()
        try:
            duplicate = conn.execute(
                "SELECT id FROM offerings WHERE course_code = ? AND section = ? AND term = ?",
                (course_code, section, term)
            ).fetchone()

            if duplicate:
                return False, f"An offering for course {course_code}, section {section} in term '{term}' already exists!"

            conflict_msg = OfferingModel._check_instructor_conflict(
                conn, parsed_instructor, term, normalized_days, start_time, end_time
            )
            if conflict_msg:
                return False, conflict_msg

            conn.execute(
                """INSERT INTO offerings (course_code, section, term, days, start_time, end_time, capacity, instructor_id)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (course_code, section, term, normalized_days, (start_time or "").strip(), (end_time or "").strip(), parsed_capacity, parsed_instructor)
            )
            conn.commit()
            return True, "Offering added successfully!"
        finally:
            conn.close()

    @staticmethod
    def update_offering(offering_id, section, term, days, start_time, end_time, capacity, instructor_id=None):
        _ensure_instructor_column()
        offering = OfferingModel.get_offering_by_id(offering_id)
        if not offering:
            return False, "Offering not found."

        course_code = offering['course_code']
        section = (section or "").strip()
        term = (term or "").strip().upper()

        is_valid, msg, parsed_capacity, normalized_days = OfferingModel._validate_offering_fields(
            course_code, section, term, days, start_time, end_time, capacity
        )
        if not is_valid:
            return False, msg

        parsed_instructor = int(instructor_id) if instructor_id and str(instructor_id).isdigit() else None

        conn = get_db_connection()
        try:
            duplicate = conn.execute(
                "SELECT id FROM offerings WHERE course_code = ? AND section = ? AND term = ? AND id != ?",
                (course_code, section, term, int(offering_id))
            ).fetchone()

            if duplicate:
                return False, f"An offering for course {course_code}, section {section} in term '{term}' already exists!"

            conflict_msg = OfferingModel._check_instructor_conflict(
                conn, parsed_instructor, term, normalized_days, start_time, end_time, exclude_offering_id=offering_id
            )
            if conflict_msg:
                return False, conflict_msg

            conn.execute(
                """UPDATE offerings 
                   SET section = ?, term = ?, days = ?, start_time = ?, end_time = ?, capacity = ?, instructor_id = ?
                   WHERE id = ?""",
                (section, term, normalized_days, (start_time or "").strip(), (end_time or "").strip(), parsed_capacity, parsed_instructor, int(offering_id))
            )
            conn.commit()
            return True, "Offering updated successfully!"
        finally:
            conn.close()

    @staticmethod
    def delete_offering(offering_id):
        _ensure_instructor_column()
        try:
            offering_id = int(offering_id)
        except (TypeError, ValueError):
            return False, "Invalid Offering ID."

        conn = get_db_connection()
        try:
            offering = conn.execute("SELECT id FROM offerings WHERE id = ?", (offering_id,)).fetchone()
            if not offering:
                return False, "Offering not found."

            try:
                conn.execute("DELETE FROM student_schedules WHERE offering_id = ?", (offering_id,))
            except Exception:
                pass

            conn.execute("DELETE FROM offerings WHERE id = ?", (offering_id,))
            conn.commit()
            return True, "Offering deleted successfully!"
        except Exception as e:
            return False, f"Error deleting offering: {e}"
        finally:
            conn.close()


class PrerequisiteModel:
    @staticmethod
    def get_all_prerequisites():
        conn = get_db_connection()
        try:
            prereqs = conn.execute("SELECT * FROM prerequisites").fetchall()
            return [dict(p) for p in prereqs]
        finally:
            conn.close()

    @staticmethod
    def get_prerequisite_by_id(prereq_id):
        try:
            prereq_id = int(prereq_id)
        except (TypeError, ValueError):
            return None

        conn = get_db_connection()
        try:
            prereq = conn.execute("SELECT * FROM prerequisites WHERE id = ?", (prereq_id,)).fetchone()
            return dict(prereq) if prereq else None
        except Exception:
            return None
        finally:
            conn.close()

    @staticmethod
    def _has_circular_dependency(course_code, prereq_code, ignore_id=None, conn=None):
        should_close = False
        if conn is None:
            conn = get_db_connection()
            should_close = True

        queue = collections.deque([prereq_code])
        visited = {prereq_code}

        try:
            while queue:
                curr = queue.popleft()
                if curr == course_code:
                    return True

                try:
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
                except Exception:
                    rows = conn.execute(
                        "SELECT prereq_code FROM prerequisites WHERE course_code = ?", 
                        (curr,)
                    ).fetchall()

                for row in rows:
                    next_p = row['prereq_code']
                    if next_p not in visited:
                        visited.add(next_p)
                        queue.append(next_p)
            return False
        finally:
            if should_close:
                conn.close()

    @staticmethod
    def add_prerequisite(course_code, prereq_code):
        course_code = (course_code or "").strip().upper()
        prereq_code = (prereq_code or "").strip().upper()

        if not course_code or not prereq_code:
            return False, "Both Course and Prerequisite Course are required."

        conn = get_db_connection()
        try:
            c1 = conn.execute("SELECT code FROM courses WHERE code = ?", (course_code,)).fetchone()
            c2 = conn.execute("SELECT code FROM courses WHERE code = ?", (prereq_code,)).fetchone()

            if not c1 or not c2:
                return False, "One or both selected courses do not exist."

            if course_code == prereq_code:
                return False, "A course cannot be a prerequisite of itself!"

            existing = conn.execute(
                "SELECT 1 FROM prerequisites WHERE course_code = ? AND prereq_code = ?",
                (course_code, prereq_code)
            ).fetchone()
            if existing:
                return False, "This prerequisite relation already exists!"

            if PrerequisiteModel._has_circular_dependency(course_code, prereq_code, conn=conn):
                return False, f"Cannot add dependency! Doing so creates a circular loop ({course_code} -> {prereq_code})."

            conn.execute(
                "INSERT INTO prerequisites (course_code, prereq_code) VALUES (?, ?)",
                (course_code, prereq_code)
            )
            conn.commit()
            return True, "Prerequisite added successfully!"
        finally:
            conn.close()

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
        try:
            prereq_exists = conn.execute("SELECT code FROM courses WHERE code = ?", (new_prereq_code,)).fetchone()
            if not prereq_exists:
                return False, "Selected prerequisite course does not exist."

            if course_code == new_prereq_code:
                return False, "A course cannot be a prerequisite of itself!"

            try:
                existing = conn.execute(
                    "SELECT 1 FROM prerequisites WHERE id != ? AND course_code = ? AND prereq_code = ?",
                    (int(prereq_id), course_code, new_prereq_code)
                ).fetchone()
            except Exception:
                existing = conn.execute(
                    "SELECT 1 FROM prerequisites WHERE course_code = ? AND prereq_code = ?",
                    (course_code, new_prereq_code)
                ).fetchone()

            if existing:
                return False, "This prerequisite relation already exists!"

            if PrerequisiteModel._has_circular_dependency(course_code, new_prereq_code, ignore_id=int(prereq_id), conn=conn):
                return False, f"Cannot update dependency! Doing so creates a circular loop ({course_code} -> {new_prereq_code})."

            try:
                conn.execute(
                    "UPDATE prerequisites SET prereq_code = ? WHERE id = ?",
                    (new_prereq_code, int(prereq_id))
                )
            except Exception:
                conn.execute(
                    "UPDATE prerequisites SET prereq_code = ? WHERE course_code = ?",
                    (new_prereq_code, course_code)
                )
            conn.commit()
            return True, "Prerequisite relation updated successfully!"
        finally:
            conn.close()

    @staticmethod
    def delete_prerequisite(prereq_id):
        conn = get_db_connection()
        try:
            try:
                prereq_id_int = int(prereq_id)
                conn.execute("DELETE FROM prerequisites WHERE id = ?", (prereq_id_int,))
            except Exception:
                conn.execute("DELETE FROM prerequisites WHERE ROWID = ?", (prereq_id,))
            conn.commit()
            return True, "Prerequisite deleted successfully!"
        finally:
            conn.close()


class StudentManagementModel:
    @staticmethod
    def get_users_by_role(role="student"):
        conn = get_db_connection()
        try:
            try:
                users = conn.execute(
                    "SELECT id, full_name, email, university_id, role, COALESCE(status, 'active') as status FROM users WHERE role = ?",
                    (role,)
                ).fetchall()
            except Exception:
                users = conn.execute(
                    "SELECT id, full_name, email, university_id, role, 'active' as status FROM users WHERE role = ?",
                    (role,)
                ).fetchall()
            return [dict(u) for u in users]
        finally:
            conn.close()

    @staticmethod
    def update_student_status(user_id, new_status):
        if new_status not in ['active', 'pending']:
            return False, "Invalid status value."

        conn = get_db_connection()
        try:
            conn.execute(
                "UPDATE users SET status = ? WHERE id = ?",
                (new_status, int(user_id))
            )
            conn.commit()
            return True, f"Account status updated to {new_status}."
        except Exception as e:
            return False, f"Error updating status: {e}"
        finally:
            conn.close()

    @staticmethod
    def delete_student(user_id):
        conn = get_db_connection()
        try:
            conn.execute("DELETE FROM users WHERE id = ?", (int(user_id),))
            conn.commit()
            return True, "Account deleted successfully."
        except Exception as e:
            return False, f"Error deleting user: {e}"
        finally:
            conn.close()