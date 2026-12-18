from db import get_db_connection


class InstructorRepository:
    @staticmethod
    def find_assigned_courses(instructor_id):
        conn = get_db_connection()
        try:
            rows = conn.execute("""
                SELECT o.id as offering_id, o.course_code, o.section, o.term, o.days,
                       o.start_time, o.end_time, o.capacity,
                       c.name as course_name, c.credits, c.department,
                       (SELECT COUNT(*) FROM student_schedules WHERE offering_id = o.id) as enrolled_count
                FROM offerings o
                JOIN courses c ON o.course_code = c.code
                WHERE o.instructor_id = ?
            """, (int(instructor_id),)).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    @staticmethod
    def find_offering_by_id_and_instructor(offering_id, instructor_id):
        conn = get_db_connection()
        try:
            row = conn.execute(
                """
                SELECT o.*, c.name as course_name
                FROM offerings o
                JOIN courses c ON o.course_code = c.code
                WHERE o.id = ? AND o.instructor_id = ?
                """,
                (int(offering_id), int(instructor_id))
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    @staticmethod
    def find_enrolled_students(offering_id):
        conn = get_db_connection()
        try:
            rows = conn.execute("""
                SELECT s.id as schedule_id, s.grade, u.id as user_id, u.full_name, u.email, u.university_id
                FROM student_schedules s
                JOIN users u ON s.user_id = u.id
                WHERE s.offering_id = ?
            """, (int(offering_id),)).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    @staticmethod
    def schedule_belongs_to_instructor(schedule_id, offering_id, instructor_id):
        conn = get_db_connection()
        try:
            row = conn.execute("""
                SELECT s.id FROM student_schedules s
                JOIN offerings o ON s.offering_id = o.id
                WHERE s.id = ? AND o.id = ? AND o.instructor_id = ?
            """, (int(schedule_id), int(offering_id), int(instructor_id))).fetchone()
            return row is not None
        finally:
            conn.close()

    @staticmethod
    def update_grade(schedule_id, grade):
        conn = get_db_connection()
        try:
            conn.execute(
                "UPDATE student_schedules SET grade = ? WHERE id = ?",
                (grade, int(schedule_id))
            )
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def delete_schedule(schedule_id):
        conn = get_db_connection()
        try:
            conn.execute("DELETE FROM student_schedules WHERE id = ?", (int(schedule_id),))
            conn.commit()
        finally:
            conn.close()
