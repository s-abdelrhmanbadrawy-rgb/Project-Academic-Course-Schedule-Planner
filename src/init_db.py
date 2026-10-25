import os
import sqlite3
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash
from db import get_db_connection

# تحميل متغيرات البيئة من ملف .env بنفس طريقة config.py
basedir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
load_dotenv(os.path.join(basedir, '.env'))

def init_db():
    schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
    conn = get_db_connection()
    
    with open(schema_path, 'r', encoding='utf-8') as f:
        conn.executescript(f.read())

    # قراءة بيانات الأدمن من ملف .env
    admin_email = os.environ.get('ADMIN_EMAIL', 'admin@academic.edu').strip().lower()
    admin_password = os.environ.get('ADMIN_PASSWORD', 'Admin123456')
    admin_id = os.environ.get('ADMIN_UNIVERSITY_ID', 'ADM001').strip()
    admin_name = os.environ.get('ADMIN_FULL_NAME', 'System Administrator').strip()

    existing_admin = conn.execute("SELECT id FROM users WHERE email = ? OR role = 'admin'", (admin_email,)).fetchone()
    if not existing_admin:
        conn.execute(
            """INSERT INTO users (full_name, email, university_id, password_hash, role)
               VALUES (?, ?, ?, ?, ?)""",
            (admin_name, admin_email, admin_id, generate_password_hash(admin_password), 'admin')
        )
        print(f"Initial Admin user created with password from .env successfully.")
    else:
        # تحديث كلمة المرور للحساب الموجود بالفعل إذا تم تغييرها في .env
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE email = ?",
            (generate_password_hash(admin_password), admin_email)
        )
        print(f"Admin password updated from .env successfully.")

    conn.commit()
    conn.close()
    print("Database initialized successfully.")

if __name__ == '__main__':
    init_db()