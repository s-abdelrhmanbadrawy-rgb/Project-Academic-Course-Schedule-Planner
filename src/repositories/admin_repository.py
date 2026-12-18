from db import get_db_connection


class CourseRepository:
    @staticmethod
    def find_all():
        conn = get_db_connection()
        try:
            rows = conn.execute("SELECT * FROM courses ORDER BY code").fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    @staticmethod
    def find_by_code(code):
        conn = get_db_connection()
        try:
            row = conn.execute("SELECT * FROM courses WHERE code = ?", (code,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    @staticmethod
    def create(code, name, credits, department):
        conn = get_db_connection()
        try:
            conn.execute(
                "INSERT INTO courses (code, name, credits, department) VALUES (?, ?, ?, ?)",
                (code, name, credits, department)
            )
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def update(code, name, credits, department):
        conn = get_db_connection()
        try:
            conn.execute(
                "UPDATE courses SET name = ?, credits = ?, department = ? WHERE code = ?",
                (name, credits, department, code)
            )
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def has_offerings(code):
        conn = get_db_connection()
        try:
            row = conn.execute("SELECT id FROM offerings WHERE course_code = ?", (code,)).fetchone()
            return row is not None
        finally:
            conn.close()

    @staticmethod
    def is_referenced_in_prerequisites(code):
        conn = get_db_connection()
        try:
            row = conn.execute(
                "SELECT course_code FROM prerequisites WHERE course_code = ? OR prereq_code = ?",
                (code, code)
            ).fetchone()
            return row is not None
        finally:
            conn.close()

    @staticmethod
    def delete(code):
        conn = get_db_connection()
        try:
            conn.execute("DELETE FROM courses WHERE code = ?", (code,))
            conn.commit()
        finally:
            conn.close()


class OfferingRepository:
    @staticmethod
    def find_all():
        conn = get_db_connection()
        try:
            rows = conn.execute("""
                SELECT o.*, c.name as course_name, u.full_name as instructor_name
                FROM offerings o
                LEFT JOIN courses c ON o.course_code = c.code
                LEFT JOIN users u ON o.instructor_id = u.id
                ORDER BY o.course_code, o.section, o.term
            """).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    @staticmethod
    def find_by_id(offering_id):
        conn = get_db_connection()
        try:
            row = conn.execute("SELECT * FROM offerings WHERE id = ?", (offering_id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    @staticmethod
    def find_instructor_offerings_in_term(instructor_id, term, exclude_offering_id=None):
        conn = get_db_connection()
        try:
            if exclude_offering_id is not None:
                rows = conn.execute("""
                    SELECT o.course_code, o.section, o.days, o.start_time, o.end_time, u.full_name
                    FROM offerings o
                    JOIN users u ON o.instructor_id = u.id
                    WHERE o.instructor_id = ? AND UPPER(o.term) = ? AND o.id != ?
                """, (instructor_id, term, int(exclude_offering_id))).fetchall()
            else:
                rows = conn.execute("""
                    SELECT o.course_code, o.section, o.days, o.start_time, o.end_time, u.full_name
                    FROM offerings o
                    JOIN users u ON o.instructor_id = u.id
                    WHERE o.instructor_id = ? AND UPPER(o.term) = ?
                """, (instructor_id, term)).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    @staticmethod
    def find_duplicate(course_code, section, term, exclude_id=None):
        conn = get_db_connection()
        try:
            if exclude_id is not None:
                row = conn.execute(
                    "SELECT id FROM offerings WHERE course_code = ? AND section = ? AND term = ? AND id != ?",
                    (course_code, section, term, int(exclude_id))
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT id FROM offerings WHERE course_code = ? AND section = ? AND term = ?",
                    (course_code, section, term)
                ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    @staticmethod
    def has_enrolled_students(offering_id):
        conn = get_db_connection()
        try:
            row = conn.execute("SELECT 1 FROM student_schedules WHERE offering_id = ?", (int(offering_id),)).fetchone()
            return row is not None
        finally:
            conn.close()

    @staticmethod
    def create(course_code, section, term, days, start_time, end_time, capacity, instructor_id):
        conn = get_db_connection()
        try:
            conn.execute(
                """INSERT INTO offerings (course_code, section, term, days, start_time, end_time, capacity, instructor_id)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (course_code, section, term, days, start_time, end_time, capacity, instructor_id)
            )
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def update(offering_id, section, term, days, start_time, end_time, capacity, instructor_id):
        conn = get_db_connection()
        try:
            conn.execute(
                """UPDATE offerings
                   SET section = ?, term = ?, days = ?, start_time = ?, end_time = ?, capacity = ?, instructor_id = ?
                   WHERE id = ?""",
                (section, term, days, start_time, end_time, capacity, instructor_id, int(offering_id))
            )
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def delete(offering_id):
        conn = get_db_connection()
        try:
            conn.execute("DELETE FROM offerings WHERE id = ?", (offering_id,))
            conn.commit()
        finally:
            conn.close()


class PrerequisiteRepository:
    @staticmethod
    def find_all():
        conn = get_db_connection()
        try:
            rows = conn.execute("""
                SELECT p.*, c1.name as course_name, c2.name as prereq_name
                FROM prerequisites p
                JOIN courses c1 ON p.course_code = c1.code
                JOIN courses c2 ON p.prereq_code = c2.code
                ORDER BY p.course_code
            """).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    @staticmethod
    def find_by_id(prereq_id):
        conn = get_db_connection()
        try:
            row = conn.execute("SELECT * FROM prerequisites WHERE id = ?", (prereq_id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    @staticmethod
    def find_prereq_codes(course_code, ignore_id=None):
        conn = get_db_connection()
        try:
            if ignore_id is not None:
                rows = conn.execute(
                    "SELECT prereq_code FROM prerequisites WHERE course_code = ? AND id != ?",
                    (course_code, ignore_id)
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT prereq_code FROM prerequisites WHERE course_code = ?",
                    (course_code,)
                ).fetchall()
            return [r['prereq_code'] for r in rows]
        finally:
            conn.close()

    @staticmethod
    def exists(course_code, prereq_code, exclude_id=None):
        conn = get_db_connection()
        try:
            if exclude_id is not None:
                row = conn.execute(
                    "SELECT 1 FROM prerequisites WHERE id != ? AND course_code = ? AND prereq_code = ?",
                    (int(exclude_id), course_code, prereq_code)
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT 1 FROM prerequisites WHERE course_code = ? AND prereq_code = ?",
                    (course_code, prereq_code)
                ).fetchone()
            return row is not None
        finally:
            conn.close()

    @staticmethod
    def create(course_code, prereq_code):
        conn = get_db_connection()
        try:
            conn.execute(
                "INSERT INTO prerequisites (course_code, prereq_code) VALUES (?, ?)",
                (course_code, prereq_code)
            )
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def update(prereq_id, new_prereq_code):
        conn = get_db_connection()
        try:
            conn.execute(
                "UPDATE prerequisites SET prereq_code = ? WHERE id = ?",
                (new_prereq_code, int(prereq_id))
            )
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def delete(prereq_id):
        conn = get_db_connection()
        try:
            conn.execute("DELETE FROM prerequisites WHERE id = ?", (int(prereq_id),))
            conn.commit()
        finally:
            conn.close()


class UserManagementRepository:
    @staticmethod
    def find_user_role_status(user_id):
        conn = get_db_connection()
        try:
            row = conn.execute("SELECT id, role, status FROM users WHERE id = ?", (int(user_id),)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    @staticmethod
    def find_by_role(role="student"):
        conn = get_db_connection()
        try:
            rows = conn.execute(
                "SELECT id, full_name, email, university_id, role, status FROM users WHERE role = ? ORDER BY full_name",
                (role,)
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    @staticmethod
    def update_status(user_id, new_status):
        conn = get_db_connection()
        try:
            conn.execute("UPDATE users SET status = ? WHERE id = ?", (new_status, int(user_id)))
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def delete(user_id):
        conn = get_db_connection()
        try:
            conn.execute("DELETE FROM users WHERE id = ?", (int(user_id),))
            conn.commit()
        finally:
            conn.close()
