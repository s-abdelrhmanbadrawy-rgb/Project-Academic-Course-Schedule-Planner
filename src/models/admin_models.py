# 1. Qu'amyt el courses (FR-17)
courses_db = [
    {
        "code": "CSAI 203",
        "name": "Software Engineering",
        "credits": 3,
        "department": "Computer Science"
    },
    {
        "code": "CSAI 201",
        "name": "Data Structures",
        "credits": 3,
        "department": "Computer Science"
    }
]

# 2. Qu'amyt el offerings / section schedule (FR-18)
offerings_db = [
    {
        "id": 1,
        "course_code": "CSAI 203",
        "section": "S1",
        "term": "Fall 2026",
        "schedule": "Sun/Tue 10:00 AM",
        "capacity": 30
    }
]

# 3. Qu'amyt el prerequisites (FR-19)
prerequisites_db = [
    {
        "id": 1,
        "course_code": "CSAI 203",
        "prereq_code": "CSAI 201"
    }
]


class CourseModel:
    @staticmethod
    def get_all_courses():
        return courses_db

    @staticmethod
    def add_course(code, name, credits, department):
        for course in courses_db:
            if course['code'].upper() == code.upper():
                return False, "Course code already exists!"
        
        new_course = {
            "code": code.upper(),
            "name": name,
            "credits": int(credits),
            "department": department
        }
        courses_db.append(new_course)
        return True, "Course added successfully!"

    @staticmethod
    def delete_course(code):
        global courses_db
        courses_db = [c for c in courses_db if c['code'].upper() != code.upper()]
        return True, "Course deleted successfully!"


class OfferingModel:
    @staticmethod
    def get_all_offerings():
        return offerings_db

    @staticmethod
    def add_offering(course_code, section, term, schedule, capacity):
        new_id = len(offerings_db) + 1
        new_offering = {
            "id": new_id,
            "course_code": course_code.upper(),
            "section": section,
            "term": term,
            "schedule": schedule,
            "capacity": int(capacity)
        }
        offerings_db.append(new_offering)
        return True, "Offering added successfully!"

    @staticmethod
    def delete_offering(offering_id):
        global offerings_db
        offerings_db = [o for o in offerings_db if o['id'] != int(offering_id)]
        return True, "Offering deleted successfully!"


class PrerequisiteModel:
    @staticmethod
    def get_all_prerequisites():
        return prerequisites_db

    @staticmethod
    def add_prerequisite(course_code, prereq_code):
        course_code = course_code.upper()
        prereq_code = prereq_code.upper()

        if course_code == prereq_code:
            return False, "A course cannot be a prerequisite of itself!"

        for item in prerequisites_db:
            if item['course_code'] == course_code and item['prereq_code'] == prereq_code:
                return False, "This prerequisite relation already exists!"

        new_id = len(prerequisites_db) + 1
        prerequisites_db.append({
            "id": new_id,
            "course_code": course_code,
            "prereq_code": prereq_code
        })
        return True, "Prerequisite added successfully!"

    @staticmethod
    def delete_prerequisite(prereq_id):
        global prerequisites_db
        prerequisites_db = [p for p in prerequisites_db if p['id'] != int(prereq_id)]
        return True, "Prerequisite deleted successfully!"