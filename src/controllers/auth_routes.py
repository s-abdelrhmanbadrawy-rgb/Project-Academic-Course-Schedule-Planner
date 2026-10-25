from urllib.parse import urlparse, urljoin
from flask import Blueprint, request, render_template, redirect, url_for, flash, session
from models.user_model import UserModel

auth_bp = Blueprint('auth', __name__)

def is_safe_url(target):
    """Prevents Open Redirect vulnerabilities by ensuring redirect is internal."""
    ref_url = urlparse(request.host_url)
    test_url = urlparse(urljoin(request.host_url, target))
    return test_url.scheme in ('http', 'https') and ref_url.netloc == test_url.netloc

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip()
        role = request.form.get('role', 'student').strip()
        university_id = request.form.get('university_id', '').strip() if role == 'student' else None
        department = request.form.get('department', '').strip() if role == 'instructor' else None
        password = request.form.get('password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()
        security_question = request.form.get('security_question', '').strip()
        security_answer = request.form.get('security_answer', '').strip()

        success, msg = UserModel.register_user(
            full_name, email, university_id, role, password, confirm_password, department, security_question, security_answer
        )
        if success:
            flash(msg, 'success')
            return redirect(url_for('auth.login'))
        else:
            flash(msg, 'danger')

    return render_template('auth/register.html')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        success, msg, user = UserModel.authenticate_user(email, password)
        if success:
            # Check if account status is pending for ANY role
            if user.get('status') == 'pending':
                flash('Your account is pending admin approval. Please wait for an administrator to approve it.', 'warning')
                return render_template('auth/login.html')

            session['user_id'] = user['id']
            session['role'] = user['role']
            session['full_name'] = user['full_name']  # Save user's name for navbar display

            flash(msg, 'success')

            next_page = request.args.get('next')
            if next_page and is_safe_url(next_page):
                return redirect(next_page)

            # Role-Based Routing
            if user['role'] == 'admin':
                return redirect(url_for('admin.admin_dashboard'))
            elif user['role'] == 'instructor':
                return redirect(url_for('instructor.my_courses'))
            else:
                return redirect(url_for('student.search_courses'))
        else:
            flash(msg, 'danger')

    return render_template('auth/login.html')

@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    user_info = None
    if request.method == 'POST':
        action = request.form.get('action')
        
        # Step 1: Find user by email or university ID
        if action == 'search_user':
            identifier = request.form.get('identifier', '').strip()
            user = UserModel.get_user_by_email(identifier)
            if not user:
                from db import get_db_connection
                conn = get_db_connection()
                row = conn.execute("SELECT * FROM users WHERE university_id = ?", (identifier,)).fetchone()
                conn.close()
                user = dict(row) if row else None

            if user and user.get('security_question'):
                user_info = user
            else:
                flash("User not found or no security question set.", "danger")

        # Step 2: Verify security answer
        elif action == 'verify_answer':
            identifier = request.form.get('identifier')
            answer = request.form.get('security_answer')
            
            success, msg, user = UserModel.verify_security_answer(identifier, answer)
            if success:
                session['reset_user_id'] = user['id']
                return redirect(url_for('auth.reset_password'))
            else:
                flash(msg, "danger")
                user_info = UserModel.get_user_by_email(identifier)

    return render_template('auth/forgot_password.html', user_info=user_info)

@auth_bp.route('/reset-password', methods=['GET', 'POST'])
def reset_password():
    user_id = session.get('reset_user_id')
    if not user_id:
        flash("Unauthorized reset request.", "danger")
        return redirect(url_for('auth.forgot_password'))

    if request.method == 'POST':
        new_password = request.form.get('password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()

        if not new_password or new_password != confirm_password:
            flash("Passwords do not match.", "danger")
        else:
            success, msg = UserModel.update_password(user_id, new_password)
            if success:
                session.pop('reset_user_id', None)
                flash(msg, "success")
                return redirect(url_for('auth.login'))
            else:
                flash(msg, "danger")

    return render_template('auth/reset_password.html')

@auth_bp.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))