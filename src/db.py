import sqlite3
import os

DATABASE_PATH = os.path.join(os.path.dirname(__file__), '..', 'academic_planner.db')

def get_db_connection():
    """فتح اتصال مع قاعدة البيانات SQLite وإرجاع الكائن."""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row  # للوصول للبيانات بأسماء الأعمدة (like dictionary)
    conn.execute("PRAGMA foreign_keys = ON;")  # تفعيل حماية العلاقات والـ Foreign Keys
    return conn