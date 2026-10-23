import os
import sqlite3
from db import get_db_connection

def init_db():
    schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
    conn = get_db_connection()
    
    with open(schema_path, 'r', encoding='utf-8') as f:
        conn.executescript(f.read())
    
    conn.commit()
    conn.close()
    print("Database initialized successfully.")

if __name__ == '__main__':
    init_db()