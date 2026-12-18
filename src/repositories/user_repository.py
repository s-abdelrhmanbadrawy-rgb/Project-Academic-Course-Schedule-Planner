from db import get_db_connection


class UserRepository:
    @staticmethod
    def find_by_id(user_id):
        conn = get_db_connection()
        try:
            row = conn.execute(
                "SELECT id, full_name, email, university_id, role, status, department, security_question FROM users WHERE id = ?",
                (user_id,)
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    @staticmethod
    def find_by_email(email):
        conn = get_db_connection()
        try:
            row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    @staticmethod
    def find_by_full_name_ci(full_name):
        conn = get_db_connection()
        try:
            row = conn.execute(
                "SELECT id FROM users WHERE LOWER(full_name) = LOWER(?)",
                (full_name,)
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    @staticmethod
    def find_by_university_id(university_id):
        conn = get_db_connection()
        try:
            row = conn.execute(
                "SELECT id FROM users WHERE university_id = ?",
                (university_id,)
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    @staticmethod
    def find_by_email_or_university_id(value):
        conn = get_db_connection()
        try:
            row = conn.execute(
                "SELECT * FROM users WHERE LOWER(email) = ? OR LOWER(university_id) = ?",
                (value, value)
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    @staticmethod
    def create_user(full_name, email, university_id, password_hash, role, department, security_question, security_answer):
        conn = get_db_connection()
        try:
            conn.execute(
                """INSERT INTO users (full_name, email, university_id, password_hash, role, status, department, security_question, security_answer)
                   VALUES (?, ?, ?, ?, ?, 'pending', ?, ?, ?)""",
                (full_name, email, university_id, password_hash, role, department, security_question, security_answer)
            )
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def update_password_hash(user_id, password_hash):
        conn = get_db_connection()
        try:
            conn.execute(
                "UPDATE users SET password_hash = ? WHERE id = ?",
                (password_hash, user_id)
            )
            conn.commit()
        finally:
            conn.close()
