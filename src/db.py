import sqlite3
import os
from dotenv import load_dotenv

load_dotenv()

DEFAULT_DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'academic_planner.db')
DATABASE_PATH = os.getenv('DATABASE_PATH', DEFAULT_DB_PATH)

def get_db_connection():
    """فتح اتصال مع قاعدة البيانات SQLite وإرجاع الكائن."""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row  # للوصول للبيانات بأسماء الأعمدة (like dictionary)
    conn.execute("PRAGMA foreign_keys = ON;")  # تفعيل حماية العلاقات والـ Foreign Keys
    return conn