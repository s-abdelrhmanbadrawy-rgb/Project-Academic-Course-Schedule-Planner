courses_db = [
    {"code": "CSAI 203", "name": "Software Engineering", "credits": 3, "department": "Computer Science"},
    {"code": "CSAI 201", "name": "Data Structures", "credits": 3, "department": "Computer Science"}
]

offerings_db = [
    {
        "id": 1, 
        "course_code": "CSAI 203", 
        "section": "S1", 
        "term": "Fall 2026", 
        "days": "ST",           # Sun / Tue
        "start_time": "10:00", 
        "end_time": "11:30", 
        "capacity": 30
    }
]

prerequisites_db = [
    {"id": 1, "course_code": "CSAI 203", "prereq_code": "CSAI 201"}
]

# Stub function to integrate with Team Member (FR-11 / Timetable Module)
def is_offering_in_any_timetable(offering_id):
    # Currently returns False as a stub until integration with SQLite/Timetable db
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
        return courses_db

    @staticmethod
    def get_course_by_code(code):
        code = (code or "").strip().upper()
        for course in courses_db:
            if course['code'] == code:
                return course
        return None

    @staticmethod
    def add_course(code, name, credits, department):
        code = (code or "").strip().upper()
        department = (department or "").strip()

        if not code:
            return False, "Course code is required."

        is_valid, msg, parsed_credits = CourseModel._validate_course_fields(name, credits)
        if not is_valid:
            return False, msg

        for course in courses_db:
            if course['code'] == code:
                return False, "Course code already exists!"

        courses_db.append({
            "code": code,
            "name": (name or "").strip(),
            "credits": parsed_credits,
            "department": department
        })
        return True, "Course added successfully!"

    @staticmethod
    def update_course(code, name, credits, department):
        code = (code or "").strip().upper()
        department = (department or "").strip()

        course = CourseModel.get_course_by_code(code)
        if not course:
            return False, "Course not found."

        is_valid, msg, parsed_credits = CourseModel._validate_course_fields(name, credits)
        if not is_valid:
            return False, msg

        course['name'] = (name or "").strip()
        course['credits'] = parsed_credits
        course['department'] = department
        return True, "Course updated successfully!"

    @staticmethod
    def delete_course(code):
        global courses_db
        code = (code or "").strip().upper()

        for offering in offerings_db:
            if offering['course_code'] == code:
                return False, f"Cannot delete course {code} because it has existing course offerings."

        for prereq in prerequisites_db:
            if prereq['course_code'] == code or prereq['prereq_code'] == code:
                return False, f"Cannot delete course {code} because it is referenced in prerequisites."

        courses_db = [c for c in courses_db if c['code'] != code]
        return True, "Course deleted successfully!"


class OfferingModel:
    @staticmethod
    def get_all_offerings():
        return offerings_db

    @staticmethod
    def get_offering_by_id(offering_id):
        try:
            offering_id = int(offering_id)
        except (TypeError, ValueError):
            return None
        for offering in offerings_db:
            if offering['id'] == offering_id:
                return offering
        return None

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

        course_exists = any(c['code'] == course_code for c in courses_db)
        if not course_exists:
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

        new_id = max((o["id"] for o in offerings_db), default=0) + 1
        offerings_db.append({
            "id": new_id,
            "course_code": (course_code or "").strip().upper(),
            "section": (section or "").strip(),
            "term": (term or "").strip(),
            "days": (days or "").strip(),
            "start_time": (start_time or "").strip(),
            "end_time": (end_time or "").strip(),
            "capacity": parsed_capacity
        })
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

        offering['section'] = (section or "").strip()
        offering['term'] = (term or "").strip()
        offering['days'] = (days or "").strip()
        offering['start_time'] = (start_time or "").strip()
        offering['end_time'] = (end_time or "").strip()
        offering['capacity'] = parsed_capacity
        return True, "Offering updated successfully!"

    @staticmethod
    def delete_offering(offering_id):
        global offerings_db
        try:
            offering_id = int(offering_id)
        except (TypeError, ValueError):
            return False, "Invalid Offering ID."

        if is_offering_in_any_timetable(offering_id):
            return False, "Cannot delete offering because it is currently part of a saved timetable."

        offerings_db = [o for o in offerings_db if o['id'] != offering_id]
        return True, "Offering deleted successfully!"


class PrerequisiteModel:
    @staticmethod
    def get_all_prerequisites():
        return prerequisites_db

    @staticmethod
    def get_prerequisite_by_id(prereq_id):
        try:
            prereq_id = int(prereq_id)
        except (TypeError, ValueError):
            return None
        for item in prerequisites_db:
            if item['id'] == prereq_id:
                return item
        return None

    @staticmethod
    def _has_circular_dependency(course_code, prereq_code, ignore_id=None):
        visited = set()
        queue = [prereq_code]

        while queue:
            current = queue.pop(0)
            if current == course_code:
                return True
            visited.add(current)
            for item in prerequisites_db:
                if ignore_id is not None and item['id'] == ignore_id:
                    continue
                if item['course_code'] == current and item['prereq_code'] not in visited:
                    queue.append(item['prereq_code'])

        return False

    @staticmethod
    def add_prerequisite(course_code, prereq_code):
        course_code = (course_code or "").strip().upper()
        prereq_code = (prereq_code or "").strip().upper()

        if not course_code or not prereq_code:
            return False, "Both Course and Prerequisite Course are required."

        course_exists = any(c['code'] == course_code for c in courses_db)
        prereq_exists = any(c['code'] == prereq_code for c in courses_db)

        if not course_exists or not prereq_exists:
            return False, "One or both selected courses do not exist."

        if course_code == prereq_code:
            return False, "A course cannot be a prerequisite of itself!"

        for item in prerequisites_db:
            if item['course_code'] == course_code and item['prereq_code'] == prereq_code:
                return False, "This prerequisite relation already exists!"

        if PrerequisiteModel._has_circular_dependency(course_code, prereq_code):
            return False, f"Cannot add dependency! Doing so creates a circular loop ({course_code} -> {prereq_code})."

        new_id = max((p["id"] for p in prerequisites_db), default=0) + 1
        prerequisites_db.append({
            "id": new_id,
            "course_code": course_code,
            "prereq_code": prereq_code
        })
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

        prereq_exists = any(c['code'] == new_prereq_code for c in courses_db)
        if not prereq_exists:
            return False, "Selected prerequisite course does not exist."

        if course_code == new_prereq_code:
            return False, "A course cannot be a prerequisite of itself!"

        for item in prerequisites_db:
            if item['id'] != int(prereq_id) and item['course_code'] == course_code and item['prereq_code'] == new_prereq_code:
                return False, "This prerequisite relation already exists!"

        if PrerequisiteModel._has_circular_dependency(course_code, new_prereq_code, ignore_id=int(prereq_id)):
            return False, f"Cannot update dependency! Doing so creates a circular loop ({course_code} -> {new_prereq_code})."

        prereq_item['prereq_code'] = new_prereq_code
        return True, "Prerequisite relation updated successfully!"

    @staticmethod
    def delete_prerequisite(prereq_id):
        global prerequisites_db
        prerequisites_db = [p for p in prerequisites_db if p['id'] != int(prereq_id)]
        return True, "Prerequisite deleted successfully!"