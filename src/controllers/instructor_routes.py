from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from functools import wraps
from models.instructor_models import InstructorModel

instructor_bp = Blueprint('instructor', __name__)

def instructor_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('auth.login'))
        if session.get('role') != 'instructor':
            flash("Access restricted to instructors only.", "danger")
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function


# 1. لوحة الدكتور (قائمة الكورسات الخاصة به)
@instructor_bp.route('/my-courses')
@instructor_required
def my_courses():
    instructor_id = session.get('user_id')
    courses = InstructorModel.get_assigned_courses(instructor_id)
    return render_template('instructor/dashboard.html', courses=courses)


# 2. صفحة تفاصيل الكورس (إدارة الطلاب والدرجات)
@instructor_bp.route('/course/<int:offering_id>')
@instructor_required
def course_details(offering_id):
    instructor_id = session.get('user_id')
    offering, students = InstructorModel.get_course_enrolled_students(offering_id, instructor_id)
    
    if not offering:
        flash("Course offering not found or not assigned to you.", "danger")
        return redirect(url_for('instructor.my_courses'))

    return render_template('instructor/course_details.html', offering=offering, students=students)


# 3. حفظ درجة الطالب
@instructor_bp.route('/update-grade', methods=['POST'])
@instructor_required
def update_grade():
    schedule_id = request.form.get('schedule_id')
    grade = request.form.get('grade')
    offering_id = request.form.get('offering_id')

    success, msg = InstructorModel.update_student_grade(schedule_id, grade)
    flash(msg, 'success' if success else 'danger')
    return redirect(url_for('instructor.course_details', offering_id=offering_id))


# 4. حذف طالب من الكورس (Drop)
@instructor_bp.route('/drop-student', methods=['POST'])
@instructor_required
def drop_student():
    schedule_id = request.form.get('schedule_id')
    offering_id = request.form.get('offering_id')

    success, msg = InstructorModel.remove_student_from_course(schedule_id)
    flash(msg, 'success' if success else 'danger')
    return redirect(url_for('instructor.course_details', offering_id=offering_id))