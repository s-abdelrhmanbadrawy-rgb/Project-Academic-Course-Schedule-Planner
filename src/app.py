import os
import sys
from flask import Flask, redirect, url_for, session
from flask_wtf.csrf import CSRFProtect

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from config import config_by_name
from controllers.admin_routes import admin_bp
from controllers.auth_routes import auth_bp
from controllers.student_routes import student_bp
from controllers.instructor_routes import instructor_bp

csrf = CSRFProtect()


def create_app(config_name='development'):
    app = Flask(__name__, template_folder='views')

    config_class = config_by_name[config_name]
    app.config.from_object(config_class)

    if config_name == 'production':
        secret_key = os.environ.get('SECRET_KEY')
        if not secret_key:
            raise RuntimeError("SECRET_KEY environment variable is required in production.")
        app.config['SECRET_KEY'] = secret_key

    csrf.init_app(app)

    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(student_bp, url_prefix='/student')
    app.register_blueprint(instructor_bp, url_prefix='/instructor')

    @app.route('/')
    def home():
        user_id = session.get('user_id')
        role = session.get('role')

        if not user_id:
            return redirect(url_for('auth.login'))

        if role == 'admin':
            return redirect(url_for('admin.admin_dashboard'))
        elif role == 'instructor':
            return redirect(url_for('instructor.my_courses'))
        elif role == 'student':
            return redirect(url_for('student.search_courses'))

        return redirect(url_for('auth.login'))

    return app