import sqlite3
import config
from db import get_db_connection
from models.timetable_generator import find_conflict, overlaps

_OFFERING_COLS = """o.id AS offering_id, o.id AS id, o.course_code, c.name AS course_name, c.credits, c.department,
                    o.section, o.term, o.days, o.start_time, o.end_time, o.capacity,
                    u.full_name AS instructor_name,
                    (SELECT COUNT(*) FROM student_schedules s WHERE s.offering_id=o.id) AS enrolled"""
_FROM = """FROM offerings o JOIN courses c ON c.code=o.course_code
           LEFT JOIN users u ON u.id=o.instructor_id"""

class StudentCourseModel:
    @staticmethod
    def get_all_departments():
        conn = get_db_connection()
        try:
            return [r[0] for r in conn.execute("SELECT DISTINCT department FROM courses ORDER BY 1")]
        finally:
            conn.close()

    @staticmethod
    def get_available_courses(search_query="", department="", day_filter="", term_filter="FALL"):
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
    def get_offerings_by_ids(ids):
        ids = [int(i) for i in ids if str(i).isdigit()]
        if not ids:
            return []
        conn = get_db_connection()
        try:
            q = ",".join("?" * len(ids))
            return conn.execute(f"SELECT {_OFFERING_COLS} {_FROM} WHERE o.id IN ({q})", ids).fetchall()
        finally:
            conn.close()

    @staticmethod
    def check_time_conflicts(offerings):
        pair = find_conflict(offerings)
        if pair:
            return True, f"Time conflict between {pair[0]['course_code']} and {pair[1]['course_code']}."
        return False, ""

    @staticmethod
    def _passed_codes(conn, user_id):
        rows = conn.execute("""SELECT DISTINCT o.course_code FROM student_schedules s
            JOIN offerings o ON o.id=s.offering_id WHERE s.user_id=? AND s.grade<>'N/A' AND s.grade<>'F'""",
                            (user_id,)).fetchall()
        return {r[0] for r in rows}

    @staticmethod
    def save_student_schedule(user_id, offering_ids, term):
        term = (term or "FALL").upper()
        offerings = StudentCourseModel.get_offerings_by_ids(offering_ids)
        if not offerings or len(offerings) != len(set(str(i) for i in offering_ids)):
            return False, "One or more selected sections do not exist."
        if any(o["term"] != term for o in offerings):
            return False, "All sections must belong to the selected term."
        codes = [o["course_code"] for o in offerings]
        if len(codes) != len(set(codes)):
            return False, "You selected two sections of the same course."

        conn = get_db_connection()
        try:
            passed = StudentCourseModel._passed_codes(conn, user_id)
            existing = conn.execute(f"""SELECT {_OFFERING_COLS}, s.grade {_FROM}
                JOIN student_schedules s ON s.offering_id=o.id WHERE s.user_id=? AND o.term=?""",
                                    (user_id, term)).fetchall()
            existing_codes = {e["course_code"] for e in existing}
            for o in offerings:
                code = o["course_code"]
                if code in passed:
                    return False, f"You have already passed {code}."
                if code in existing_codes:
                    return False, f"{code} is already in your schedule for this term."
                missing = [r[0] for r in conn.execute(
                    "SELECT prereq_code FROM prerequisites WHERE course_code=?", (code,)) if r[0] not in passed]
                if missing:
                    return False, f"Missing prerequisite(s) for {code}: {', '.join(missing)}."
                if o["enrolled"] >= o["capacity"]:
                    return False, f"{code} section {o['section']} is full."
            conflict, msg = StudentCourseModel.check_time_conflicts(offerings)
            if conflict:
                return False, msg
            for o in offerings:
                for e in existing:
                    if overlaps(o, e):
                        return False, f"{o['course_code']} conflicts with {e['course_code']} already in your schedule."
            stats = StudentCourseModel.get_student_gpa_stats(user_id, term)
            total = sum(o["credits"] for o in offerings) + sum(e["credits"] for e in existing)
            if total > stats["max_credits"]:
                return False, (f"Credit limit exceeded: {total} credits requested, "
                               f"maximum allowed is {stats['max_credits']}.")
            try:
                for o in offerings:
                    conn.execute("INSERT INTO student_schedules(user_id,offering_id) VALUES(?,?)",
                                 (user_id, o["offering_id"]))
                conn.commit()
            except sqlite3.IntegrityError:
                conn.rollback()
                return False, "Registration failed (duplicate enrolment)."
        finally:
            conn.close()
        return True, f"Schedule saved: {len(offerings)} course(s) registered."

    @staticmethod
    def get_student_saved_schedule(user_id, term):
        conn = get_db_connection()
        try:
            return conn.execute(f"""SELECT {_OFFERING_COLS}, s.id AS schedule_id, s.grade
                {_FROM} JOIN student_schedules s ON s.offering_id=o.id
                WHERE s.user_id=? AND o.term=? ORDER BY o.course_code""", (user_id, term.upper())).fetchall()
        finally:
            conn.close()

    @staticmethod
    def get_course_info_by_id(user_id, offering_id):
        conn = get_db_connection()
        try:
            return conn.execute(f"""SELECT {_OFFERING_COLS}, s.grade
                {_FROM} JOIN student_schedules s ON s.offering_id=o.id
                WHERE s.user_id=? AND o.id=?""", (user_id, offering_id)).fetchone()
        finally:
            conn.close()

    @staticmethod
    def _gpa(rows):
        graded = [r for r in rows if r["grade"] in config.GRADE_POINTS]
        credits = sum(r["credits"] for r in graded)
        if not credits:
            return None, 0
        pts = sum(config.GRADE_POINTS[r["grade"]] * r["credits"] for r in graded)
        return round(pts / credits, 2), credits

    @staticmethod
    def get_student_gpa_stats(user_id, term):
        conn = get_db_connection()
        try:
            rows = conn.execute("""SELECT o.term, c.credits, s.grade FROM student_schedules s
                JOIN offerings o ON o.id=s.offering_id JOIN courses c ON c.code=o.course_code
                WHERE s.user_id=?""", (user_id,)).fetchall()
        finally:
            conn.close()
        term_gpa, term_credits = StudentCourseModel._gpa([r for r in rows if r["term"] == term.upper()])
        cgpa, total_credits = StudentCourseModel._gpa(rows)
        low = cgpa is not None and cgpa < config.LOW_GPA_LIMIT
        return {
            "term_gpa": term_gpa,
            "sgpa": term_gpa if term_gpa is not None else "N/A",
            "term_credits": term_credits,
            "cumulative_gpa": cgpa,
            "cgpa": cgpa if cgpa is not None else 0.0,
            "total_credits": total_credits,
            "total_graded_credits": total_credits,
            "max_credits": config.LOW_GPA_MAX_CREDITS if low else config.MAX_CREDITS,
            "max_allowed_credits": config.LOW_GPA_MAX_CREDITS if low else config.MAX_CREDITS,
        }

    @staticmethod
    def drop_student_course(user_id, offering_id):
        try:
            offering_id = int(offering_id)
        except (TypeError, ValueError):
            return False, "Invalid course selection."
        conn = get_db_connection()
        try:
            row = conn.execute("SELECT id, grade FROM student_schedules WHERE user_id=? AND offering_id=?",
                               (user_id, offering_id)).fetchone()
            if not row:
                return False, "Course not found in your schedule."
            if row["grade"] != "N/A":
                return False, "A graded course cannot be dropped."
            conn.execute("DELETE FROM student_schedules WHERE id=?", (row["id"],))
            conn.commit()
        finally:
            conn.close()
        return True, "Course dropped."