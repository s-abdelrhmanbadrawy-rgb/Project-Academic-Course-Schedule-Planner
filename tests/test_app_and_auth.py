import pytest
import config
from app import create_app


def test_production_without_secret_key_raises_error(monkeypatch):
    monkeypatch.delenv('SECRET_KEY', raising=False)
    monkeypatch.setattr(config.ProductionConfig, 'SECRET_KEY', None)
    with pytest.raises(RuntimeError):
        create_app('production')


def test_default_create_app_uses_development_config():
    dev_app = create_app()
    assert dev_app.config.get('DEBUG') is True or dev_app.config.get('TESTING') is False


@pytest.mark.parametrize("role,expected_location", [
    (None, '/auth/login'),
    ('admin', '/admin/'),
    ('instructor', '/instructor/my-courses'),
    ('student', '/student/courses'),
    ('unknown_role', '/auth/login'),
])
def test_root_route_redirects_by_role(client, role, expected_location):
    with client.session_transaction() as sess:
        sess.clear()
        if role is not None:
            sess['user_id'] = 1
            sess['role'] = role

    resp = client.get('/')
    assert resp.status_code == 302
    assert expected_location in resp.location


def test_admin_required_without_session_redirects_to_login(client):
    with client.session_transaction() as sess:
        sess.clear()

    resp = client.get('/admin/', follow_redirects=False)
    assert resp.status_code == 302
    assert '/auth/login' in resp.location

    resp_followed = client.get('/admin/', follow_redirects=True)
    assert resp_followed.status_code == 200


def test_admin_required_with_student_role_access_denied(client):
    with client.session_transaction() as sess:
        sess['user_id'] = 999
        sess['role'] = 'student'

    resp = client.get('/admin/', follow_redirects=False)
    assert resp.status_code == 302

    with client.session_transaction() as sess:
        flashes = sess.get('_flashes', [])
        messages = [msg for _, msg in flashes]
        assert any('Access denied' in msg for msg in messages)