import re
from werkzeug.security import generate_password_hash, check_password_hash
from repositories.user_repository import UserRepository

EMAIL_REGEX = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'


class UserModel:
    @staticmethod
    def get_user_by_id(user_id):
        return UserRepository.find_by_id(user_id)

    @staticmethod
    def get_user_by_email(email):
        return UserRepository.find_by_email(email)

    @staticmethod
    def register_user(full_name, email, university_id, role, password, confirm_password, department=None, security_question=None, security_answer=None):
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
            university_id = None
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

        try:
            if UserRepository.find_by_full_name_ci(full_name):
                return False, "This full name is already taken. Please enter a unique name."

            if UserRepository.find_by_email(email):
                return False, "Email address is already registered."

            if role == 'student' and university_id and UserRepository.find_by_university_id(university_id):
                return False, "University ID is already registered."

            password_hash = generate_password_hash(password)
            UserRepository.create_user(
                full_name, email, university_id, password_hash,
                role, department, security_question, security_answer
            )
            return True, "Registration successful! Your account is pending admin approval."
        except Exception as e:
            return False, f"Registration failed: {e}"

    @staticmethod
    def verify_security_answer(email_or_id, answer):
        val = (email_or_id or "").strip().lower()
        ans = (answer or "").strip().lower()
        user = UserRepository.find_by_email_or_university_id(val)

        if not user:
            return False, "User not found.", None

        if user['security_answer'] and user['security_answer'].lower() == ans:
            return True, "Identity verified!", user
        return False, "Incorrect security answer.", None

    @staticmethod
    def update_password(user_id, new_password):
        try:
            hashed_password = generate_password_hash(new_password)
            UserRepository.update_password_hash(user_id, hashed_password)
            return True, "Password updated successfully!"
        except Exception as e:
            return False, f"Failed to update password: {e}"

    @staticmethod
    def authenticate_user(email, password):
        email = (email or "").strip().lower()
        password = password or ""

        if not email or not password:
            return False, "Invalid credentials.", None

        user = UserRepository.find_by_email(email)
        if not user or not check_password_hash(user['password_hash'], password):
            return False, "Invalid credentials.", None

        return True, "Login successful!", user
