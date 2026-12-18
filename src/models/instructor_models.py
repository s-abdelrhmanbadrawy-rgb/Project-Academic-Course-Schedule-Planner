from repositories.instructor_repository import InstructorRepository


class InstructorModel:
    @staticmethod
    def get_assigned_courses(instructor_id):
        return InstructorRepository.find_assigned_courses(instructor_id)

    @staticmethod
    def get_course_enrolled_students(offering_id, instructor_id):
        offering = InstructorRepository.find_offering_by_id_and_instructor(offering_id, instructor_id)
        if not offering:
            return None, []
        students = InstructorRepository.find_enrolled_students(offering_id)
        return offering, students

    @staticmethod
    def update_student_grade(schedule_id, grade, instructor_id, offering_id):
        try:
            if not InstructorRepository.schedule_belongs_to_instructor(schedule_id, offering_id, instructor_id):
                return False, "Unauthorized or invalid schedule record."
            InstructorRepository.update_grade(schedule_id, (grade or "N/A").strip())
            return True, "Grade updated successfully!"
        except Exception as e:
            return False, f"Error updating grade: {e}"

    @staticmethod
    def remove_student_from_course(schedule_id, instructor_id, offering_id):
        try:
            if not InstructorRepository.schedule_belongs_to_instructor(schedule_id, offering_id, instructor_id):
                return False, "Unauthorized or invalid schedule record."
            InstructorRepository.delete_schedule(schedule_id)
            return True, "Student dropped from course successfully!"
        except Exception as e:
            return False, f"Error dropping student: {e}"
