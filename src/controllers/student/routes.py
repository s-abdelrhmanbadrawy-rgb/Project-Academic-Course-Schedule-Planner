from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from functools import wraps
from models.student_models import StudentCourseModel
from models.timetable_generator import TimetableGenerator

student_bp = Blueprint('student', __name__)

def student_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('auth.login'))
        if session.get('role') != 'student':
            flash("Access restricted to students only.", "danger")
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return decorated_function

@student_bp.route('/courses', methods=['GET'])
@student_required
def search_courses():
    user_id = session.get('user_id')
    search_query = request.args.get('q', '')
    department = request.args.get('dept', '')
    day_filter = request.args.get('day', '')
    selected_term = request.args.get('term', 'FALL').upper()

    offerings = StudentCourseModel.get_available_courses(
        search_query=search_query,
        department=department,
        day_filter=day_filter,
        term_filter=selected_term
    )
    
    departments = StudentCourseModel.get_all_departments()
    gpa_stats = StudentCourseModel.get_student_gpa_stats(user_id, selected_term)

    return render_template(
        'student/courses.html',
        offerings=offerings,
        departments=departments,
        search_query=search_query,
        selected_dept=department,
        selected_day=day_filter,
        selected_term=selected_term,
        gpa_stats=gpa_stats
    )

@student_bp.route('/register-courses', methods=['POST'])
@student_required
def register_courses():
    user_id = session.get('user_id')
    offering_ids = request.form.getlist('offering_ids')
    selected_term = request.form.get('term', 'FALL').upper()

    if not offering_ids:
        flash("Please select at least one course section to register.", "warning")
        return redirect(url_for('student.search_courses', term=selected_term))

    selected_offerings = StudentCourseModel.get_offerings_by_ids(offering_ids)

    has_conflict, conflict_msg = StudentCourseModel.check_time_conflicts(selected_offerings)
    if has_conflict:
        flash(conflict_msg, "danger")
        return redirect(url_for('student.search_courses', term=selected_term))

    success, msg = StudentCourseModel.save_student_schedule(user_id, offering_ids, selected_term)
    if success:
        flash(msg, "success")
        return redirect(url_for('student.view_schedule', term=selected_term))
    else:
        flash(msg, "danger")
        return redirect(url_for('student.search_courses', term=selected_term))

@student_bp.route('/generate-timetable', methods=['POST'])
@student_required
def generate_timetable():
    selected_ids = request.form.getlist('offering_ids')
    selected_term = request.form.get('term', 'FALL').upper()
    
    if not selected_ids:
        flash("Please select at least one course section.", "warning")
        return redirect(url_for('student.search_courses', term=selected_term))

    all_offerings = StudentCourseModel.get_available_courses(term_filter=selected_term)
    chosen_offerings = [o for o in all_offerings if str(o['offering_id']) in selected_ids]

    valid_schedules = TimetableGenerator.generate_schedules(chosen_offerings)

    return render_template('student/timetable.html', schedules=valid_schedules, selected_term=selected_term)

@student_bp.route('/save-schedule', methods=['POST'])
@student_required
def save_schedule():
    user_id = session.get('user_id')
    offering_ids = request.form.getlist('offering_ids')
    selected_term = request.form.get('term', 'FALL').upper()

    if not offering_ids:
        flash("No schedule selected to save.", "danger")
        return redirect(url_for('student.search_courses', term=selected_term))

    success, msg = StudentCourseModel.save_student_schedule(user_id, offering_ids, selected_term)
    if success:
        flash(msg, "success")
        return redirect(url_for('student.view_schedule', term=selected_term))
    else:
        flash(msg, "danger")
        return redirect(url_for('student.search_courses', term=selected_term))

@student_bp.route('/schedule', methods=['GET'])
@student_required
def view_schedule():
    user_id = session.get('user_id')
    selected_term = request.args.get('term', 'FALL').upper()
    schedule_items = StudentCourseModel.get_student_saved_schedule(user_id, selected_term)
    
    total_credits = sum([int(item['credits']) for item in schedule_items])
    gpa_stats = StudentCourseModel.get_student_gpa_stats(user_id, selected_term)

    return render_template(
        'student/schedule.html', 
        schedule_items=schedule_items,
        selected_term=selected_term,
        total_credits=total_credits,
        gpa_stats=gpa_stats
    )

@student_bp.route('/grades', methods=['GET'])
@student_required
def my_grades():
    user_id = session.get('user_id')
    selected_term = request.args.get('term', 'FALL').upper()
    schedule_items = StudentCourseModel.get_student_saved_schedule(user_id, selected_term)
    gpa_stats = StudentCourseModel.get_student_gpa_stats(user_id, selected_term)
    
    return render_template(
        'student/grades.html', 
        schedule_items=schedule_items,
        gpa_stats=gpa_stats,
        selected_term=selected_term
    )

@student_bp.route('/course-info/<int:offering_id>', methods=['GET'])
@student_required
def course_info(offering_id):
    user_id = session.get('user_id')
    course_data = StudentCourseModel.get_course_info_by_id(user_id, offering_id)

    if not course_data:
        flash("Course not found in your schedule.", "danger")
        return redirect(url_for('student.my_grades'))

    return render_template('student/course_info.html', course=course_data)

@student_bp.route('/drop-course', methods=['POST'])
@student_required
def drop_course():
    user_id = session.get('user_id')
    offering_id = request.form.get('offering_id')

    if not offering_id:
        flash("Invalid course selection for drop.", "danger")
        return redirect(url_for('student.my_grades'))

    success, msg = StudentCourseModel.drop_student_course(user_id, offering_id)
    if success:
        flash(msg, "info")
    else:
        flash(msg, "danger")

    return redirect(url_for('student.my_grades'))