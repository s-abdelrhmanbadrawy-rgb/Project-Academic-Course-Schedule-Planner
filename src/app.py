import os
import sys
from flask import Flask, redirect, url_for, session
from flask_wtf.csrf import CSRFProtect

# Add current folder to sys.path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from config import Config
from controllers.admin_routes import admin_bp
from controllers.auth_routes import auth_bp
from controllers.student_routes import student_bp
from controllers.instructor_routes import instructor_bp

# 1. Create Flask App
app = Flask(__name__, template_folder='views')

# 2. Load Config
app.config.from_object(Config)

# 3. Enable CSRF Protection
csrf = CSRFProtect(app)

# 4. Register Blueprints with explicit prefixes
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


if __name__ == '__main__':
    app.run(debug=app.config['DEBUG'])