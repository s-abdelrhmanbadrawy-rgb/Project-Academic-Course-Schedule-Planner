import os
import sys

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
from db import get_db_connection

def add_status_column():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("ALTER TABLE users ADD COLUMN status TEXT NOT NULL DEFAULT 'active'")
        conn.commit()
        print("Successfully added 'status' column to 'users' table!")
    except Exception as e:
        print(f"Column might already exist or error: {e}")
    finally:
        conn.close()

if __name__ == '__main__':
    add_status_column()