from flask import Blueprint, render_template, request, redirect, url_for, flash
from models.admin_models import CourseModel, OfferingModel, PrerequisiteModel, StudentManagementModel
from auth import admin_required

admin_bp = Blueprint('admin', __name__, template_folder='../views')


# --- FR-17: Course Management ---
@admin_bp.route('/')
@admin_required
def admin_dashboard():
    return render_template('admin/courses.html', courses=CourseModel.get_all_courses())

@admin_bp.route('/courses/add', methods=['POST'])
@admin_required
def add_course():
    success, message = CourseModel.add_course(
        request.form.get('code'),
        request.form.get('name'),
        request.form.get('credits'),
        request.form.get('department')
    )
    flash(message, 'success' if success else 'danger')
    return redirect(url_for('admin.admin_dashboard'))

@admin_bp.route('/courses/edit/<code>', methods=['GET'])
@admin_required
def edit_course_page(code):
    course = CourseModel.get_course_by_code(code)
    if not course:
        flash("Course not found.", "danger")
        return redirect(url_for('admin.admin_dashboard'))
    return render_template('admin/edit_course.html', course=course)

@admin_bp.route('/courses/edit/<code>', methods=['POST'])
@admin_required
def update_course(code):
    success, message = CourseModel.update_course(
        code,
        request.form.get('name'),
        request.form.get('credits'),
        request.form.get('department')
    )
    flash(message, 'success' if success else 'danger')
    if success:
        return redirect(url_for('admin.admin_dashboard'))
    return redirect(url_for('admin.edit_course_page', code=code))

@admin_bp.route('/courses/delete/<code>', methods=['POST'])
@admin_required
def delete_course(code):
    success, message = CourseModel.delete_course(code)
    flash(message, 'success' if success else 'danger')
    return redirect(url_for('admin.admin_dashboard'))


# --- FR-18: Course Offerings ---
@admin_bp.route('/offerings')
@admin_required
def manage_offerings():
    instructors = StudentManagementModel.get_users_by_role('instructor')
    # عرض الكورسات غير المطروحة فقط لمنع التشتت عند إضافة offering جديد
    unoffered_courses = CourseModel.get_unoffered_courses()
    return render_template(
        'admin/offerings.html', 
        courses=unoffered_courses, 
        offerings=OfferingModel.get_all_offerings(),
        instructors=instructors
    )

@admin_bp.route('/offerings/add', methods=['POST'])
@admin_required
def add_offering():
    success, message = OfferingModel.add_offering(
        request.form.get('course_code'),
        request.form.get('section'),
        request.form.get('term'),
        request.form.get('days'),
        request.form.get('start_time'),
        request.form.get('end_time'),
        request.form.get('capacity'),
        request.form.get('instructor_id')
    )
    flash(message, 'success' if success else 'danger')
    return redirect(url_for('admin.manage_offerings'))

@admin_bp.route('/offerings/edit/<int:offering_id>', methods=['GET'])
@admin_required
def edit_offering_page(offering_id):
    offering = OfferingModel.get_offering_by_id(offering_id)
    if not offering:
        flash("Offering not found.", "danger")
        return redirect(url_for('admin.manage_offerings'))
    
    instructors = StudentManagementModel.get_users_by_role('instructor')
    return render_template('admin/edit_offering.html', offering=offering, instructors=instructors)

@admin_bp.route('/offerings/edit/<int:offering_id>', methods=['POST'])
@admin_required
def update_offering(offering_id):
    success, message = OfferingModel.update_offering(
        offering_id,
        request.form.get('section'),
        request.form.get('term'),
        request.form.get('days'),
        request.form.get('start_time'),
        request.form.get('end_time'),
        request.form.get('capacity'),
        request.form.get('instructor_id')
    )
    flash(message, 'success' if success else 'danger')
    if success:
        return redirect(url_for('admin.manage_offerings'))
    return redirect(url_for('admin.edit_offering_page', offering_id=offering_id))

@admin_bp.route('/offerings/delete/<int:offering_id>', methods=['POST'])
@admin_required
def delete_offering(offering_id):
    success, message = OfferingModel.delete_offering(offering_id)
    flash(message, 'success' if success else 'danger')
    return redirect(url_for('admin.manage_offerings'))


# --- FR-19: Prerequisites Management ---
@admin_bp.route('/prerequisites')
@admin_required
def manage_prerequisites():
    return render_template('admin/prerequisites.html', courses=CourseModel.get_all_courses(), prereqs=PrerequisiteModel.get_all_prerequisites())

@admin_bp.route('/prerequisites/add', methods=['POST'])
@admin_required
def add_prerequisite():
    success, message = PrerequisiteModel.add_prerequisite(
        request.form.get('course_code'),
        request.form.get('prereq_code')
    )
    flash(message, 'success' if success else 'danger')
    return redirect(url_for('admin.manage_prerequisites'))

@admin_bp.route('/prerequisites/edit/<int:prereq_id>', methods=['GET'])
@admin_required
def edit_prerequisite_page(prereq_id):
    prereq = PrerequisiteModel.get_prerequisite_by_id(prereq_id)
    if not prereq:
        flash("Prerequisite relation not found.", "danger")
        return redirect(url_for('admin.manage_prerequisites'))
    return render_template('admin/edit_prerequisite.html', prereq=prereq, courses=CourseModel.get_all_courses())

@admin_bp.route('/prerequisites/edit/<int:prereq_id>', methods=['POST'])
@admin_required
def update_prerequisite(prereq_id):
    success, message = PrerequisiteModel.update_prerequisite(
        prereq_id,
        request.form.get('prereq_code')
    )
    flash(message, 'success' if success else 'danger')
    if success:
        return redirect(url_for('admin.manage_prerequisites'))
    return redirect(url_for('admin.edit_prerequisite_page', prereq_id=prereq_id))

@admin_bp.route('/prerequisites/delete/<int:prereq_id>', methods=['POST'])
@admin_required
def delete_prerequisite(prereq_id):
    success, message = PrerequisiteModel.delete_prerequisite(prereq_id)
    flash(message, 'success' if success else 'danger')
    return redirect(url_for('admin.manage_prerequisites'))


# --- Accounts Management (Students & Instructors) ---
@admin_bp.route('/students')
@admin_required
def manage_students():
    students = StudentManagementModel.get_users_by_role('student')
    instructors = StudentManagementModel.get_users_by_role('instructor')
    return render_template('admin/students.html', students=students, instructors=instructors)

@admin_bp.route('/students/status/<int:user_id>', methods=['POST'])
@admin_required
def update_student_status(user_id):
    new_status = request.form.get('status')
    success, message = StudentManagementModel.update_student_status(user_id, new_status)
    flash(message, 'success' if success else 'danger')
    return redirect(url_for('admin.manage_students'))

@admin_bp.route('/students/delete/<int:user_id>', methods=['POST'])
@admin_required
def delete_student(user_id):
    success, message = StudentManagementModel.delete_student(user_id)
    flash(message, 'success' if success else 'danger')
    return redirect(url_for('admin.manage_students'))