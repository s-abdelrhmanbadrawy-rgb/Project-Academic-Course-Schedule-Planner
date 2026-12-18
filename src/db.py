import sqlite3
from flask import current_app


class DatabaseManager:
    """Singleton Pattern: ensures a single database manager instance across the app."""
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def get_connection(self, db_path=None):
        path = db_path or current_app.config['DATABASE_PATH']
        conn = sqlite3.connect(path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn


db_manager = DatabaseManager()


def get_db_connection():
    return db_manager.get_connection()
