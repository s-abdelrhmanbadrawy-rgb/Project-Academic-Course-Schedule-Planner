from flask import Flask
from controllers.admin_routes import admin_bp

app = Flask(__name__)
app.config['SECRET_KEY'] = 'dev-secret-key'

# تسجيل الـ Blueprint الخاص بالـ Admin
app.register_blueprint(admin_bp, url_prefix='/admin')

if __name__ == '__main__':
    app.run(debug=True)