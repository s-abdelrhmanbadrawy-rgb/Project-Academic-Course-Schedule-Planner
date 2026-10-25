from db import get_db_connection

def _ensure_grade_column():
    """التأكد من وجود عمود grade في جدول student_schedules"""
    conn = get_db_connection()
    try:
        conn.execute("ALTER TABLE student_schedules ADD COLUMN grade TEXT DEFAULT 'N/A'")
        conn.commit()
    except Exception:
        pass
    finally:
        conn.close()


class InstructorModel:
    @staticmethod
    def get_assigned_courses(instructor_id):
        """جلب المواد والسكاشن المخصصة لهذا الدكتور فقط"""
        conn = get_db_connection()
        try:
            courses = conn.execute("""
                SELECT o.id as offering_id, o.course_code, o.section, o.term, o.days, 
                       o.start_time, o.end_time, o.capacity,
                       c.name as course_name, c.credits, c.department,
                       (SELECT COUNT(*) FROM student_schedules WHERE offering_id = o.id) as enrolled_count
                FROM offerings o
                JOIN courses c ON o.course_code = c.code
                WHERE o.instructor_id = ?
            """, (int(instructor_id),)).fetchall()
            return [dict(c) for c in courses]
        finally:
            conn.close()

    @staticmethod
    def get_course_enrolled_students(offering_id, instructor_id):
        """جلب الطلاب المسجلين في كورس معين يخص هذا الدكتور"""
        _ensure_grade_column()
        conn = get_db_connection()
        try:
            # التأكد أولاً أن السكشن مخصص لهذا الدكتور
            offering = conn.execute(
                "SELECT o.*, c.name as course_name FROM offerings o JOIN courses c ON o.course_code = c.code WHERE o.id = ? AND o.instructor_id = ?",
                (int(offering_id), int(instructor_id))
            ).fetchone()

            if not offering:
                return None, []

            students = conn.execute("""
                SELECT s.id as schedule_id, s.grade, u.id as user_id, u.full_name, u.email, u.university_id
                FROM student_schedules s
                JOIN users u ON s.user_id = u.id
                WHERE s.offering_id = ?
            """, (int(offering_id),)).fetchall()

            return dict(offering), [dict(st) for st in students]
        finally:
            conn.close()

    @staticmethod
    def update_student_grade(schedule_id, grade):
        """تحديث درجة طالب معين"""
        _ensure_grade_column()
        conn = get_db_connection()
        try:
            conn.execute(
                "UPDATE student_schedules SET grade = ? WHERE id = ?",
                ((grade or "N/A").strip(), int(schedule_id))
            )
            conn.commit()
            return True, "Grade updated successfully!"
        except Exception as e:
            return False, f"Error updating grade: {e}"
        finally:
            conn.close()

    @staticmethod
    def remove_student_from_course(schedule_id):
        """حذف/إسقاط طالب من الكورس بواسطة الدكتور"""
        conn = get_db_connection()
        try:
            conn.execute("DELETE FROM student_schedules WHERE id = ?", (int(schedule_id),))
            conn.commit()
            return True, "Student dropped from course successfully!"
        except Exception as e:
            return False, f"Error dropping student: {e}"
        finally:
            conn.close()