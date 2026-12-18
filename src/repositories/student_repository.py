import sqlite3
from db import get_db_connection

_OFFERING_COLS = """o.id AS offering_id, o.id AS id, o.course_code, c.name AS course_name, c.credits, c.department,
                    o.section, o.term, o.days, o.start_time, o.end_time, o.capacity,
                    u.full_name AS instructor_name,
                    (SELECT COUNT(*) FROM student_schedules s WHERE s.offering_id=o.id) AS enrolled"""
_FROM = """FROM offerings o JOIN courses c ON c.code=o.course_code
           LEFT JOIN users u ON u.id=o.instructor_id"""


class StudentRepository:
    @staticmethod
    def find_all_departments():
        conn = get_db_connection()
        try:
            return [r[0] for r in conn.execute("SELECT DISTINCT department FROM courses ORDER BY 1")]
        finally:
            conn.close()

    @staticmethod
    def find_available_offerings(search_query="", department="", day_filter="", term_filter="FALL"):
        sql = f"SELECT {_OFFERING_COLS} {_FROM} WHERE o.term=?"
        params = [(term_filter or "FALL").upper()]
        if search_query:
            sql += " AND (c.code LIKE ? OR c.name LIKE ?)"
            params += [f"%{search_query}%"] * 2
        if department:
            sql += " AND c.department=?"
            params.append(department)
        if day_filter:
            sql += " AND (',' || o.days || ',') LIKE ?"
            params.append(f"%,{day_filter},%")
        conn = get_db_connection()
        try:
            return conn.execute(sql + " ORDER BY o.course_code, o.section", params).fetchall()
        finally:
            conn.close()

    @staticmethod
    def find_offerings_by_ids(ids):
        conn = get_db_connection()
        try:
            q = ",".join("?" * len(ids))
            return conn.execute(f"SELECT {_OFFERING_COLS} {_FROM} WHERE o.id IN ({q})", ids).fetchall()
        finally:
            conn.close()

    @staticmethod
    def find_passed_course_codes(user_id):
        conn = get_db_connection()
        try:
            rows = conn.execute(
                """SELECT DISTINCT o.course_code FROM student_schedules s
                   JOIN offerings o ON o.id=s.offering_id
                   WHERE s.user_id=? AND s.grade<>'N/A' AND s.grade<>'F'""",
                (user_id,)
            ).fetchall()
            return {r[0] for r in rows}
        finally:
            conn.close()

    @staticmethod
    def find_saved_schedule(user_id, term):
        conn = get_db_connection()
        try:
            return conn.execute(
                f"""SELECT {_OFFERING_COLS}, s.id AS schedule_id, s.grade
                    {_FROM} JOIN student_schedules s ON s.offering_id=o.id
                    WHERE s.user_id=? AND o.term=? ORDER BY o.course_code""",
                (user_id, term.upper())
            ).fetchall()
        finally:
            conn.close()

    @staticmethod
    def find_prerequisite_codes(course_code):
        conn = get_db_connection()
        try:
            rows = conn.execute(
                "SELECT prereq_code FROM prerequisites WHERE course_code=?",
                (course_code,)
            ).fetchall()
            return [r[0] for r in rows]
        finally:
            conn.close()

    @staticmethod
    def bulk_enroll(user_id, offering_ids):
        conn = get_db_connection()
        try:
            for oid in offering_ids:
                conn.execute(
                    "INSERT INTO student_schedules(user_id,offering_id) VALUES(?,?)",
                    (user_id, oid)
                )
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            conn.rollback()
            return False
        finally:
            conn.close()

    @staticmethod
    def find_enrolled_course_info(user_id, offering_id):
        conn = get_db_connection()
        try:
            return conn.execute(
                f"""SELECT {_OFFERING_COLS}, s.grade
                    {_FROM} JOIN student_schedules s ON s.offering_id=o.id
                    WHERE s.user_id=? AND o.id=?""",
                (user_id, offering_id)
            ).fetchone()
        finally:
            conn.close()

    @staticmethod
    def find_student_grades(user_id):
        conn = get_db_connection()
        try:
            return conn.execute(
                """SELECT o.term, c.credits, s.grade FROM student_schedules s
                   JOIN offerings o ON o.id=s.offering_id
                   JOIN courses c ON c.code=o.course_code
                   WHERE s.user_id=?""",
                (user_id,)
            ).fetchall()
        finally:
            conn.close()

    @staticmethod
    def find_schedule_record(user_id, offering_id):
        conn = get_db_connection()
        try:
            return conn.execute(
                "SELECT id, grade FROM student_schedules WHERE user_id=? AND offering_id=?",
                (user_id, offering_id)
            ).fetchone()
        finally:
            conn.close()

    @staticmethod
    def delete_schedule_record(schedule_id):
        conn = get_db_connection()
        try:
            conn.execute("DELETE FROM student_schedules WHERE id=?", (schedule_id,))
            conn.commit()
        finally:
            conn.close()
