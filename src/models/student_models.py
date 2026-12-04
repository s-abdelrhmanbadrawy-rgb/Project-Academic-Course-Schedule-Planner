from datetime import datetime
from db import get_db_connection

GRADE_POINTS = {
    'A+': 4.0, 'A': 4.0, 'A-': 3.7,
    'B+': 3.3, 'B': 3.0, 'B-': 2.7,
    'C+': 2.3, 'C': 2.0, 'C-': 1.7,
    'D+': 1.3, 'D': 1.0, 'F': 0.0
}


class StudentCourseModel:
    @staticmethod
    def get_available_courses(search_query="", department="", day_filter="", term_filter=""):
        conn = get_db_connection()
        query = """
            SELECT o.id as offering_id, o.course_code, o.section, o.term, 
                   o.days, o.start_time, o.end_time, o.capacity,
                   c.name as course_name, c.credits, c.department,
                   u.full_name as instructor_name
            FROM offerings o
            JOIN courses c ON o.course_code = c.code
            LEFT JOIN users u ON o.instructor_id = u.id
            WHERE 1=1
        """
        params = []

        if search_query:
            query += " AND (c.code LIKE ? OR c.name LIKE ?)"
            search_param = f"%{search_query.strip()}%"
            params.extend([search_param, search_param])

        if department:
            query += " AND c.department = ?"
            params.append(department.strip())

        if day_filter:
            query += " AND o.days LIKE ?"
            params.append(f"%{day_filter.strip()}%")

        if term_filter:
            query += " AND UPPER(o.term) LIKE ?"
            params.append(f"%{term_filter.strip().upper()}%")

        query += " ORDER BY c.code, o.section"
        offerings = conn.execute(query, params).fetchall()

        prereq_rows = conn.execute(
            "SELECT course_code, prereq_code FROM prerequisites"
        ).fetchall()
        prereq_map = {}
        for row in prereq_rows:
            prereq_map.setdefault(row['course_code'].upper(), []).append(row['prereq_code'].upper())

        conn.close()

        result = []
        for row in offerings:
            item = dict(row)
            item['prerequisites'] = ", ".join(prereq_map.get(item['course_code'].upper(), [])) or "None"
            result.append(item)
        return result

    @staticmethod
    def get_student_gpa_stats(user_id, current_term=None):
        conn = get_db_connection()
        try:
            records = conn.execute("""
                SELECT s.grade, c.credits, o.term
                FROM student_schedules s
                JOIN offerings o ON s.offering_id = o.id
                JOIN courses c ON o.course_code = c.code
                WHERE s.user_id = ? AND s.grade IS NOT NULL AND s.grade != 'N/A'
            """, (int(user_id),)).fetchall()

            total_points = 0.0
            total_credits = 0
            sem_points = 0.0
            sem_credits = 0

            for r in records:
                grade_str = str(r['grade']).strip().upper()
                credits = int(r['credits'])

                if grade_str not in GRADE_POINTS:
                    base_grade = grade_str[0] if grade_str else 'F'
                    if base_grade in GRADE_POINTS:
                        grade_str = base_grade

                if grade_str in GRADE_POINTS:
                    points = GRADE_POINTS[grade_str] * credits
                    total_points += points
                    total_credits += credits

                    if current_term and current_term.upper() in str(r['term']).upper():
                        sem_points += points
                        sem_credits += credits

            cgpa = round(total_points / total_credits, 2) if total_credits > 0 else 0.0
            sgpa = round(sem_points / sem_credits, 2) if sem_credits > 0 else 0.0
            max_allowed_credits = 12 if (total_credits > 0 and cgpa < 2.0) else 19

            return {
                'cgpa': cgpa,
                'sgpa': sgpa,
                'total_graded_credits': total_credits,
                'max_allowed_credits': max_allowed_credits
            }
        finally:
            conn.close()

    @staticmethod
    def _check_prerequisites(user_id, course_code, conn):
        course_code = (course_code or "").strip().upper()
        prereqs = conn.execute(
            "SELECT prereq_code FROM prerequisites WHERE course_code = ?", (course_code,)
        ).fetchall()

        if not prereqs:
            return []
            
        passed_rows = conn.execute("""
            SELECT DISTINCT o.course_code
            FROM student_schedules s
            JOIN offerings o ON s.offering_id = o.id
            WHERE s.user_id = ?
              AND s.grade IS NOT NULL
              AND s.grade != 'N/A'
              AND s.grade != 'F'
        """, (int(user_id),)).fetchall()

        passed_codes = {row['course_code'].upper() for row in passed_rows}
        unmet = [
            row['prereq_code'].upper()
            for row in prereqs
            if row['prereq_code'].upper() not in passed_codes
        ]
        return unmet

    @staticmethod
    def save_student_schedule(user_id, offering_ids, current_term="FALL"):
        conn = get_db_connection()
        try:
            offerings = StudentCourseModel.get_offerings_by_ids(offering_ids)
            requested_credits = sum([int(o['credits']) for o in offerings])
            
            all_student_courses = StudentCourseModel.get_student_saved_schedule(user_id, current_term)
            already_registered_codes = {item['course_code'].upper() for item in all_student_courses}

            for off in offerings:
                code = off['course_code'].upper()
                if code in already_registered_codes:
                    return False, f"You are already registered for {code} in {current_term}."

            for off in offerings:
                unmet = StudentCourseModel._check_prerequisites(user_id, off['course_code'], conn)
                if unmet:
                    return False, f"Cannot register for {off['course_code']}: missing prerequisite(s) -> {', '.join(unmet)}."

            for off in offerings:
                enrolled_row = conn.execute(
                    "SELECT COUNT(*) as cnt FROM student_schedules WHERE offering_id = ?",
                    (int(off['offering_id']),)
                ).fetchone()
                enrolled_count = enrolled_row['cnt'] if enrolled_row else 0
                capacity = int(off.get('capacity') or 0)
                if capacity > 0 and enrolled_count >= capacity:
                    return False, f"Section full: {off['course_code']} (Section {off['section']}) is at capacity ({enrolled_count}/{capacity})."

            stats = StudentCourseModel.get_student_gpa_stats(user_id, current_term)
            if requested_credits > stats['max_allowed_credits']:
                return False, f"Maximum credit limit exceeded! Your current GPA ({stats['cgpa']}) allows up to {stats['max_allowed_credits']} credits."

            for off_id in offering_ids:
                conn.execute(
                    "INSERT INTO student_schedules (user_id, offering_id, grade) VALUES (?, ?, 'N/A')",
                    (int(user_id), int(off_id))
                )
            conn.commit()
            return True, "Schedule registered successfully!"
        except Exception as e:
            return False, f"Error saving schedule: {e}"
        finally:
            conn.close()

    @staticmethod
    def get_student_saved_schedule(user_id, selected_term=None):
        conn = get_db_connection()
        try:
            query = """
                SELECT o.id as offering_id, o.course_code, o.section, o.term, o.days, 
                       o.start_time, o.end_time, c.name as course_name, c.credits, c.department,
                       u.full_name as instructor_name,
                       COALESCE(s.grade, 'N/A') as grade
                FROM student_schedules s
                JOIN offerings o ON s.offering_id = o.id
                JOIN courses c ON o.course_code = c.code
                LEFT JOIN users u ON o.instructor_id = u.id
                WHERE s.user_id = ?
            """
            params = [int(user_id)]
            if selected_term:
                query += " AND UPPER(o.term) LIKE ?"
                params.append(f"%{selected_term.upper()}%")

            items = conn.execute(query, params).fetchall()
            return [dict(i) for i in items]
        except Exception:
            return []
        finally:
            conn.close()

    @staticmethod
    def get_offerings_by_ids(offering_ids):
        if not offering_ids:
            return []
        conn = get_db_connection()
        placeholders = ','.join(['?'] * len(offering_ids))
        query = f"""
            SELECT o.id as offering_id, o.course_code, o.section, o.term, 
                   o.days, o.start_time, o.end_time, o.capacity,
                   c.name as course_name, c.credits, c.department,
                   u.full_name as instructor_name
            FROM offerings o
            JOIN courses c ON o.course_code = c.code
            LEFT JOIN users u ON o.instructor_id = u.id
            WHERE o.id IN ({placeholders})
        """
        rows = conn.execute(query, [int(i) for i in offering_ids]).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_all_departments():
        conn = get_db_connection()
        departments = conn.execute("SELECT DISTINCT department FROM courses WHERE department IS NOT NULL AND department != ''").fetchall()
        conn.close()
        return [d['department'] for d in departments]

    @staticmethod
    def check_time_conflicts(offerings):
        for i in range(len(offerings)):
            for j in range(i + 1, len(offerings)):
                o1 = offerings[i]
                o2 = offerings[j]
                days1 = set([d.strip() for d in o1['days'].split(',') if d.strip()])
                days2 = set([d.strip() for d in o2['days'].split(',') if d.strip()])
                common_days = days1.intersection(days2)

                if common_days:
                    t1_start = datetime.strptime(o1['start_time'], "%H:%M").time()
                    t1_end = datetime.strptime(o1['end_time'], "%H:%M").time()
                    t2_start = datetime.strptime(o2['start_time'], "%H:%M").time()
                    t2_end = datetime.strptime(o2['end_time'], "%H:%M").time()

                    if max(t1_start, t2_start) < min(t1_end, t2_end):
                        days_str = ", ".join(common_days)
                        return True, f"Time Conflict Detected: '{o1['course_code']}' and '{o2['course_code']}' overlap on {days_str}."
        return False, ""

    @staticmethod
    def drop_student_course(user_id, offering_id):
        conn = get_db_connection()
        try:
            existing = conn.execute(
                "SELECT grade FROM student_schedules WHERE user_id = ? AND offering_id = ?",
                (int(user_id), int(offering_id))
            ).fetchone()

            if existing and existing['grade'] and existing['grade'] != 'N/A':
                return False, "Cannot drop this course because a grade has already been assigned."

            conn.execute(
                "DELETE FROM student_schedules WHERE user_id = ? AND offering_id = ?",
                (int(user_id), int(offering_id))
            )
            conn.commit()
            return True, "Course dropped successfully!"
        except Exception as e:
            return False, f"Error dropping course: {e}"
        finally:
            conn.close()

    @staticmethod
    def get_course_info_by_id(user_id, offering_id):
        conn = get_db_connection()
        try:
            item = conn.execute("""
                SELECT o.id as offering_id, o.course_code, o.section, o.term, o.days, 
                       o.start_time, o.end_time, o.capacity,
                       c.name as course_name, c.credits, c.department,
                       u.full_name as instructor_name, u.email as instructor_email,
                       COALESCE(s.grade, 'N/A') as grade
                FROM student_schedules s
                JOIN offerings o ON s.offering_id = o.id
                JOIN courses c ON o.course_code = c.code
                LEFT JOIN users u ON o.instructor_id = u.id
                WHERE s.user_id = ? AND o.id = ?
            """, (int(user_id), int(offering_id))).fetchone()
            return dict(item) if item else None
        except Exception:
            return None
        finally:
            conn.close()