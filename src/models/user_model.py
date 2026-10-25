import re
from werkzeug.security import generate_password_hash, check_password_hash
from db import get_db_connection

EMAIL_REGEX = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'


def _ensure_user_columns():
    """T'keed wegod amood department, security_question, and security_answer fe table users"""
    conn = get_db_connection()
    try:
        conn.execute("ALTER TABLE users ADD COLUMN department TEXT")
    except Exception:
        pass
    try:
        conn.execute("ALTER TABLE users ADD COLUMN security_question TEXT")
    except Exception:
        pass
    try:
        conn.execute("ALTER TABLE users ADD COLUMN security_answer TEXT")
    except Exception:
        pass
    conn.commit()
    conn.close()


class UserModel:
    @staticmethod
    def get_user_by_id(user_id):
        conn = get_db_connection()
        try:
            user = conn.execute("SELECT id, full_name, email, university_id, role, status, department, security_question FROM users WHERE id = ?", (user_id,)).fetchone()
            return dict(user) if user else None
        finally:
            conn.close()

    @staticmethod
    def get_user_by_email(email):
        conn = get_db_connection()
        try:
            user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
            return dict(user) if user else None
        finally:
            conn.close()

    @staticmethod
    def register_user(full_name, email, university_id, role, password, confirm_password, department=None, security_question=None, security_answer=None):
        _ensure_user_columns()

        full_name = (full_name or "").strip()
        email = (email or "").strip().lower()
        role = (role or "student").strip().lower()
        password = password or ""
        confirm_password = confirm_password or ""
        security_question = (security_question or "").strip()
        security_answer = (security_answer or "").strip().lower()
        
        if role == 'student':
            university_id = (university_id or "").strip()
            department = ""
        elif role == 'instructor':
            university_id = ""
            department = (department or "").strip()
        else:
            role = 'student'

        if not full_name or not email or not password or not confirm_password:
            return False, "All fields are required."

        if not security_question or not security_answer:
            return False, "Security question and answer are required."

        if role == 'student' and not university_id:
            return False, "University ID is required for students."

        if role == 'instructor' and not department:
            return False, "Please select your department / specialization."

        if not re.match(EMAIL_REGEX, email):
            return False, "Invalid email address format."

        if password != confirm_password:
            return False, "Passwords do not match."

        conn = get_db_connection()
        try:
            existing_name = conn.execute("SELECT id FROM users WHERE LOWER(full_name) = LOWER(?)", (full_name,)).fetchone()
            if existing_name:
                return False, "This full name is already taken. Please enter a unique name."

            existing_email = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
            if existing_email:
                return False, "Email address is already registered."

            if role == 'student' and university_id:
                existing_id = conn.execute("SELECT id FROM users WHERE university_id = ?", (university_id,)).fetchone()
                if existing_id:
                    return False, "University ID is already registered."

            password_hash = generate_password_hash(password)

            # تم التعديل إلى 'pending' لتعليق الحساب لحين موافقة الأدمن
            conn.execute(
                """INSERT INTO users (full_name, email, university_id, password_hash, role, status, department, security_question, security_answer)
                   VALUES (?, ?, ?, ?, ?, 'pending', ?, ?, ?)""",
                (full_name, email, university_id, password_hash, role, department, security_question, security_answer)
            )
            conn.commit()
            return True, "Registration successful! Your account is pending admin approval."
        except Exception as e:
            return False, f"Registration failed: {e}"
        finally:
            conn.close()

    @staticmethod
    def verify_security_answer(email_or_id, answer):
        conn = get_db_connection()
        try:
            val = (email_or_id or "").strip().lower()
            ans = (answer or "").strip().lower()
            user = conn.execute("SELECT * FROM users WHERE LOWER(email) = ? OR LOWER(university_id) = ?", (val, val)).fetchone()
            
            if not user:
                return False, "User not found.", None
            
            if user['security_answer'] and user['security_answer'].lower() == ans:
                return True, "Identity verified!", dict(user)
            else:
                return False, "Incorrect security answer.", None
        finally:
            conn.close()

    @staticmethod
    def update_password(user_id, new_password):
        conn = get_db_connection()
        try:
            hashed_password = generate_password_hash(new_password)
            conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hashed_password, user_id))
            conn.commit()
            return True, "Password updated successfully!"
        except Exception as e:
            return False, f"Failed to update password: {e}"
        finally:
            conn.close()

    @staticmethod
    def authenticate_user(email, password):
        email = (email or "").strip().lower()
        password = password or ""

        if not email or not password:
            return False, "Invalid credentials.", None

        conn = get_db_connection()
        try:
            user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
            if not user or not check_password_hash(user['password_hash'], password):
                return False, "Invalid credentials.", None

            return True, "Login successful!", dict(user)
        finally:
            conn.close()