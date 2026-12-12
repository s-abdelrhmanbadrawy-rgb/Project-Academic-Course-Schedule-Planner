import os
from dotenv import load_dotenv

basedir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
load_dotenv(os.path.join(basedir, '.env'))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'default-dev-secret-key')
    DATABASE_PATH = os.environ.get('DATABASE_PATH', 'academic_planner.db')
    TESTING = False
    DEBUG = os.environ.get('FLASK_ENV') == 'development'

MAX_CREDITS = 19
LOW_GPA_MAX_CREDITS = 12
LOW_GPA_LIMIT = 2.0
GRADE_POINTS = {
    "A+":4.0,
    "A":4.0,
    "A-":3.7,
    "B+": 3.3,
    "B" : 3.0,
    "B-" : 2.7,
    "C+" :2.3,
    "C":2.0,
    "C-": 1.7,
    "D+":1.3,
    "D":1.0,
    "F":0.0,
}