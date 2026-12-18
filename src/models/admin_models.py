import collections
from datetime import datetime
from repositories.admin_repository import (
    CourseRepository,
    OfferingRepository,
    PrerequisiteRepository,
    UserManagementRepository,
)

VALID_DAYS = {"Sat", "Sun", "Mon", "Tue", "Wed", "Thu", "Fri"}
VALID_TERMS = {"FALL", "SPRING", "SUMMER"}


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
        return CourseRepository.find_all()

    @staticmethod
    def get_course_by_code(code):
        code = (code or "").strip().upper()
        return CourseRepository.find_by_code(code)

    @staticmethod
    def add_course(code, name, credits, department):
        code = (code or "").strip().upper()
        department = (department or "").strip()

        if not code:
            return False, "Course code is required."

        if not department:
            return False, "Department is required."

        is_valid, msg, parsed_credits = CourseModel._validate_course_fields(name, credits)
        if not is_valid:
            return False, msg

        if CourseRepository.find_by_code(code):
            return False, "Course code already exists!"

        CourseRepository.create(code, (name or "").strip(), parsed_credits, department)
        return True, "Course added successfully!"

    @staticmethod
    def update_course(code, name, credits, department):
        code = (code or "").strip().upper()
        department = (department or "").strip()

        if not department:
            return False, "Department is required."

        if not CourseRepository.find_by_code(code):
            return False, "Course not found."

        is_valid, msg, parsed_credits = CourseModel._validate_course_fields(name, credits)
        if not is_valid:
            return False, msg

        CourseRepository.update(code, (name or "").strip(), parsed_credits, department)
        return True, "Course updated successfully!"

    @staticmethod
    def delete_course(code):
        code = (code or "").strip().upper()
        if CourseRepository.has_offerings(code):
            return False, f"Cannot delete course {code} because it has existing course offerings."

        if CourseRepository.is_referenced_in_prerequisites(code):
            return False, f"Cannot delete course {code} because it is referenced in prerequisites."

        CourseRepository.delete(code)
        return True, "Course deleted successfully!"


class OfferingModel:
    @staticmethod
    def get_all_offerings():
        return OfferingRepository.find_all()

    @staticmethod
    def get_offering_by_id(offering_id):
        try:
            offering_id = int(offering_id)
        except (TypeError, ValueError):
            return None
        return OfferingRepository.find_by_id(offering_id)

    @staticmethod
    def _validate_offering_fields(course_code, section, term, days, start_time, end_time, capacity):
        course_code = (course_code or "").strip().upper()
        section = (section or "").strip()
        term = (term or "").strip().upper()
        days_str = (days or "").strip()
        start_time = (start_time or "").strip()
        end_time = (end_time or "").strip()

        if not course_code or not section or not term or not days_str or not start_time or not end_time:
            return False, "All fields (Course, Section, Term, Days, Start Time, End Time) are required.", None, None

        if term not in VALID_TERMS:
            return False, "Invalid term. Allowed: FALL, SPRING, SUMMER.", None, None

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
            return False, "Invalid time format. Must be HH:MM in 24-hour format.", None, None

        if t_start >= t_end:
            return False, "Start time must be strictly earlier than end time.", None, None

        if not CourseRepository.find_by_code(course_code):
            return False, "Selected course does not exist.", None, None

        try:
            capacity = int(capacity)
        except (TypeError, ValueError):
            return False, "Capacity must be a valid whole number.", None, None

        if capacity < 0:
            return False, "Capacity cannot be negative.", None, None

        return True, "", capacity, normalized_days

    @staticmethod
    def _check_instructor_conflict(instructor_id, term, normalized_days, start_time, end_time, exclude_offering_id=None):
        if not instructor_id:
            return None

        existing_offerings = OfferingRepository.find_instructor_offerings_in_term(
            instructor_id, term, exclude_offering_id=exclude_offering_id
        )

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
        if instructor_id and str(instructor_id).strip() != "":
            if not str(instructor_id).isdigit():
                return False, "Invalid instructor ID. Must be a number."
            parsed_instructor = int(instructor_id)
        else:
            parsed_instructor = None

        if parsed_instructor:
            user = UserManagementRepository.find_user_role_status(parsed_instructor)
            if not user or user['role'] != 'instructor':
                return False, "Selected user is not an instructor."
            if user['status'] != 'active':
                return False, "Selected instructor is not active."

        is_valid, msg, parsed_capacity, normalized_days = OfferingModel._validate_offering_fields(
            course_code, section, term, days, start_time, end_time, capacity
        )
        if not is_valid:
            return False, msg

        if OfferingRepository.find_duplicate(course_code.strip().upper(), section.strip(), term.strip().upper()):
            return False, f"An offering for course {course_code}, section {section} in term '{term}' already exists!"

        conflict_msg = OfferingModel._check_instructor_conflict(
            parsed_instructor, term.strip().upper(), normalized_days, start_time, end_time
        )
        if conflict_msg:
            return False, conflict_msg

        OfferingRepository.create(
            course_code.strip().upper(), section.strip(), term.strip().upper(),
            normalized_days, start_time.strip(), end_time.strip(), parsed_capacity, parsed_instructor
        )
        return True, "Offering added successfully!"

    @staticmethod
    def update_offering(offering_id, section, term, days, start_time, end_time, capacity, instructor_id=None):
        offering = OfferingRepository.find_by_id(int(offering_id))
        if not offering:
            return False, "Offering not found."

        if instructor_id and str(instructor_id).strip() != "":
            if not str(instructor_id).isdigit():
                return False, "Invalid instructor ID. Must be a number."
            parsed_instructor = int(instructor_id)
        else:
            parsed_instructor = None

        if parsed_instructor:
            user = UserManagementRepository.find_user_role_status(parsed_instructor)
            if not user or user['role'] != 'instructor':
                return False, "Selected user is not an instructor."
            if user['status'] != 'active':
                return False, "Selected instructor is not active."

        is_valid, msg, parsed_capacity, normalized_days = OfferingModel._validate_offering_fields(
            offering['course_code'], section, term, days, start_time, end_time, capacity
        )
        if not is_valid:
            return False, msg

        if OfferingRepository.find_duplicate(
            offering['course_code'], section.strip(), term.strip().upper(), exclude_id=offering_id
        ):
            return False, f"An offering for course {offering['course_code']}, section {section} in term '{term}' already exists!"

        if OfferingRepository.has_enrolled_students(offering_id):
            if (offering['days'] != normalized_days or
                offering['start_time'] != start_time.strip() or
                offering['end_time'] != end_time.strip() or
                offering['term'] != term.strip().upper()):
                return False, "Cannot change schedule or term because students are already enrolled."

        conflict_msg = OfferingModel._check_instructor_conflict(
            parsed_instructor, term.strip().upper(), normalized_days, start_time, end_time, exclude_offering_id=offering_id
        )
        if conflict_msg:
            return False, conflict_msg

        OfferingRepository.update(
            offering_id, section.strip(), term.strip().upper(),
            normalized_days, start_time.strip(), end_time.strip(), parsed_capacity, parsed_instructor
        )
        return True, "Offering updated successfully!"

    @staticmethod
    def delete_offering(offering_id):
        try:
            offering_id = int(offering_id)
        except (TypeError, ValueError):
            return False, "Invalid Offering ID."

        try:
            if not OfferingRepository.find_by_id(offering_id):
                return False, "Offering not found."

            if OfferingRepository.has_enrolled_students(offering_id):
                return False, "Cannot delete offering because students are enrolled in it."

            OfferingRepository.delete(offering_id)
            return True, "Offering deleted successfully!"
        except Exception as e:
            return False, f"Error deleting offering: {e}"


class PrerequisiteModel:
    @staticmethod
    def get_all_prerequisites():
        return PrerequisiteRepository.find_all()

    @staticmethod
    def get_prerequisite_by_id(prereq_id):
        try:
            prereq_id = int(prereq_id)
        except (TypeError, ValueError):
            return None
        return PrerequisiteRepository.find_by_id(prereq_id)

    @staticmethod
    def _has_circular_dependency(course_code, prereq_code, ignore_id=None):
        queue = collections.deque([prereq_code])
        visited = {prereq_code}

        while queue:
            curr = queue.popleft()
            if curr == course_code:
                return True

            for next_p in PrerequisiteRepository.find_prereq_codes(curr, ignore_id=ignore_id):
                if next_p not in visited:
                    visited.add(next_p)
                    queue.append(next_p)
        return False

    @staticmethod
    def add_prerequisite(course_code, prereq_code):
        course_code = (course_code or "").strip().upper()
        prereq_code = (prereq_code or "").strip().upper()

        if not course_code or not prereq_code:
            return False, "Both Course and Prerequisite Course are required."

        if not CourseRepository.find_by_code(course_code) or not CourseRepository.find_by_code(prereq_code):
            return False, "One or both selected courses do not exist."

        if course_code == prereq_code:
            return False, "A course cannot be a prerequisite of itself!"

        if PrerequisiteRepository.exists(course_code, prereq_code):
            return False, "This prerequisite relation already exists!"

        if PrerequisiteModel._has_circular_dependency(course_code, prereq_code):
            return False, "Cannot add dependency! Doing so creates a circular loop."

        PrerequisiteRepository.create(course_code, prereq_code)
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

        if not CourseRepository.find_by_code(new_prereq_code):
            return False, "Selected prerequisite course does not exist."

        if course_code == new_prereq_code:
            return False, "A course cannot be a prerequisite of itself!"

        if PrerequisiteRepository.exists(course_code, new_prereq_code, exclude_id=prereq_id):
            return False, "This prerequisite relation already exists!"

        if PrerequisiteModel._has_circular_dependency(course_code, new_prereq_code, ignore_id=int(prereq_id)):
            return False, "Cannot update dependency! Doing so creates a circular loop."

        PrerequisiteRepository.update(prereq_id, new_prereq_code)
        return True, "Prerequisite relation updated successfully!"

    @staticmethod
    def delete_prerequisite(prereq_id):
        if not PrerequisiteRepository.find_by_id(int(prereq_id)):
            return False, "Prerequisite relation not found."

        PrerequisiteRepository.delete(prereq_id)
        return True, "Prerequisite deleted successfully!"


class StudentManagementModel:
    @staticmethod
    def get_users_by_role(role="student"):
        return UserManagementRepository.find_by_role(role)

    @staticmethod
    def update_student_status(admin_id, user_id, new_status):
        if new_status not in ['active', 'pending', 'rejected']:
            return False, "Invalid status value."

        if int(admin_id) == int(user_id):
            return False, "You cannot change your own status."

        try:
            user = UserManagementRepository.find_user_role_status(user_id)
            if not user:
                return False, "User not found."

            if user['role'] == 'admin' and new_status != 'active':
                return False, "Cannot change an administrator's status."

            UserManagementRepository.update_status(user_id, new_status)
            return True, f"Account status updated to {new_status}."
        except Exception as e:
            return False, f"Error updating status: {e}"

    @staticmethod
    def delete_user(admin_id, user_id):
        if int(admin_id) == int(user_id):
            return False, "You cannot delete your own account."

        try:
            user = UserManagementRepository.find_user_role_status(user_id)
            if not user:
                return False, "User not found."

            if user['role'] == 'admin':
                return False, "Administrator accounts cannot be deleted."

            UserManagementRepository.delete(user_id)
            return True, "Account deleted successfully."
        except Exception as e:
            return False, f"Error deleting user: {e}"
