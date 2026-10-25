import os
import sys
from werkzeug.security import generate_password_hash

# إضافة مجلد src للمسارات
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
from db import get_db_connection

def create_admin_user():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    full_name = "System Admin"
    email = "admin@admin.com"
    university_id = "ADMIN001"
    password_hash = generate_password_hash("admin123")
    role = "admin"

    try:
        cursor.execute(
            "INSERT INTO users (full_name, email, university_id, password_hash, role) VALUES (?, ?, ?, ?, ?)",
            (full_name, email, university_id, password_hash, role)
        )
        conn.commit()
        print("Admin user created successfully!")
        print("Email: admin@admin.com")
        print("Password: admin123")
    except Exception as e:
        print(f"Error or Admin already exists: {e}")
    finally:
        conn.close()

if __name__ == '__main__':
    create_admin_user()