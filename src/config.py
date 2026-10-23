import os
from dotenv import load_dotenv

# تحديد المسار الرئيسي للمشروع لقراءة ملف .env
basedir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
load_dotenv(os.path.join(basedir, '.env'))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'default-dev-secret-key')
    DATABASE_PATH = os.environ.get('DATABASE_PATH', 'academic_planner.db')
    TESTING = False
    DEBUG = os.environ.get('FLASK_ENV') == 'development'