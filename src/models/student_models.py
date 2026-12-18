import config
from models.timetable_generator import find_conflict, overlaps
from repositories.student_repository import StudentRepository


class StudentCourseModel:
    @staticmethod
    def get_all_departments():
        return StudentRepository.find_all_departments()

    @staticmethod
    def get_available_courses(search_query="", department="", day_filter="", term_filter="FALL"):
        return StudentRepository.find_available_offerings(search_query, department, day_filter, term_filter)

    @staticmethod
    def get_offerings_by_ids(ids):
        ids = [int(i) for i in ids if str(i).isdigit()]
        if not ids:
            return []
        return StudentRepository.find_offerings_by_ids(ids)

    @staticmethod
    def check_time_conflicts(offerings):
        pair = find_conflict(offerings)
        if pair:
            return True, f"Time conflict between {pair[0]['course_code']} and {pair[1]['course_code']}."
        return False, ""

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

        passed = StudentRepository.find_passed_course_codes(user_id)
        existing = StudentRepository.find_saved_schedule(user_id, term)
        existing_codes = {e["course_code"] for e in existing}

        for o in offerings:
            code = o["course_code"]
            if code in passed:
                return False, f"You have already passed {code}."
            if code in existing_codes:
                return False, f"{code} is already in your schedule for this term."
            missing = [p for p in StudentRepository.find_prerequisite_codes(code) if p not in passed]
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
            return False, (
                f"Credit limit exceeded: {total} credits requested, "
                f"maximum allowed is {stats['max_credits']}."
            )

        if not StudentRepository.bulk_enroll(user_id, [o["offering_id"] for o in offerings]):
            return False, "Registration failed (duplicate enrolment)."

        return True, f"Schedule saved: {len(offerings)} course(s) registered."

    @staticmethod
    def get_student_saved_schedule(user_id, term):
        return StudentRepository.find_saved_schedule(user_id, term)

    @staticmethod
    def get_course_info_by_id(user_id, offering_id):
        return StudentRepository.find_enrolled_course_info(user_id, offering_id)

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
        rows = StudentRepository.find_student_grades(user_id)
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
        row = StudentRepository.find_schedule_record(user_id, offering_id)
        if not row:
            return False, "Course not found in your schedule."
        if row["grade"] != "N/A":
            return False, "A graded course cannot be dropped."
        StudentRepository.delete_schedule_record(row["id"])
        return True, "Course dropped."
