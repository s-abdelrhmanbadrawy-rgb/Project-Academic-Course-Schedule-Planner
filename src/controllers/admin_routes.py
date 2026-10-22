from flask import Blueprint, render_template, request, redirect, url_for, flash
from models.admin_models import CourseModel, OfferingModel, PrerequisiteModel

admin_bp = Blueprint('admin', __name__, template_folder='../views')

# --- FR-17: Course Management ---
@admin_bp.route('/')
def admin_dashboard():
    return render_template('admin/courses.html', courses=CourseModel.get_all_courses())

@admin_bp.route('/courses/add', methods=['POST'])
def add_course():
    code = request.form.get('code')
    name = request.form.get('name')
    credits = request.form.get('credits')
    department = request.form.get('department')

    success, message = CourseModel.add_course(code, name, credits, department)
    flash(message, 'success' if success else 'danger')
    return redirect(url_for('admin.admin_dashboard'))

@admin_bp.route('/courses/delete/<code>')
def delete_course(code):
    CourseModel.delete_course(code)
    flash("Course deleted successfully!", "info")
    return redirect(url_for('admin.admin_dashboard'))


# --- FR-18: Course Offerings ---
@admin_bp.route('/offerings')
def manage_offerings():
    courses = CourseModel.get_all_courses()
    offerings = OfferingModel.get_all_offerings()
    return render_template('admin/offerings.html', courses=courses, offerings=offerings)

@admin_bp.route('/offerings/add', methods=['POST'])
def add_offering():
    course_code = request.form.get('course_code')
    section = request.form.get('section')
    term = request.form.get('term')
    schedule = request.form.get('schedule')
    capacity = request.form.get('capacity')

    success, message = OfferingModel.add_offering(course_code, section, term, schedule, capacity)
    flash(message, 'success' if success else 'danger')
    return redirect(url_for('admin.manage_offerings'))

@admin_bp.route('/offerings/delete/<int:offering_id>')
def delete_offering(offering_id):
    OfferingModel.delete_offering(offering_id)
    flash("Offering deleted successfully!", "info")
    return redirect(url_for('admin.manage_offerings'))


# --- FR-19: Prerequisites Management ---
@admin_bp.route('/prerequisites')
def manage_prerequisites():
    courses = CourseModel.get_all_courses()
    prereqs = PrerequisiteModel.get_all_prerequisites()
    return render_template('admin/prerequisites.html', courses=courses, prereqs=prereqs)

@admin_bp.route('/prerequisites/add', methods=['POST'])
def add_prerequisite():
    course_code = request.form.get('course_code')
    prereq_code = request.form.get('prereq_code')

    success, message = PrerequisiteModel.add_prerequisite(course_code, prereq_code)
    flash(message, 'success' if success else 'danger')
    return redirect(url_for('admin.manage_prerequisites'))

@admin_bp.route('/prerequisites/delete/<int:prereq_id>')
def delete_prerequisite(prereq_id):
    PrerequisiteModel.delete_prerequisite(prereq_id)
    flash("Prerequisite deleted successfully!", "info")
    return redirect(url_for('admin.manage_prerequisites'))