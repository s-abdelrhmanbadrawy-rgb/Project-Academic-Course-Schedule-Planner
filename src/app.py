import os
import sys
from flask import Flask, redirect, url_for
from flask_wtf.csrf import CSRFProtect

# إضافة المجلد الحالي لمسارات النظام
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from config import Config
from controllers.admin_routes import admin_bp

app = Flask(__name__, template_folder='views')

# تحميل الإعدادات من ملف config.py
app.config.from_object(Config)

# تفعيل حماية CSRF على كافة أرجاء التطبيق
csrf = CSRFProtect(app)

# تسجيل الـ Blueprint الخاص بالأدمن
app.register_blueprint(admin_bp, url_prefix='/admin')


@app.route('/')
def home():
    # تحويل الصفحة الرئيسية إلى لوحة تحكم الأدمن مبدئياً
    return redirect(url_for('admin.admin_dashboard'))


if __name__ == '__main__':
    app.run(debug=app.config['DEBUG'])