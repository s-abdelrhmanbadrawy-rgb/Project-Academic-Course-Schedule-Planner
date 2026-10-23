from functools import wraps
from flask import session, redirect, url_for, flash

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # التحقق مما إذا كان المستخدم أدمن (افتراضياً True للتطوير أو حسب جلسة العمل)
        if not session.get('is_admin', True):
            flash("Access denied! Admin privileges required.", "danger")
            # توجيه آمن يمنع الـ Infinite Redirect loop
            try:
                return redirect(url_for('auth.login'))
            except Exception:
                return redirect('/')
        return f(*args, **kwargs)
    return decorated_function