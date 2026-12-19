import pytest
from unittest.mock import patch
from src.app import create_app


@pytest.fixture
def client():
    app = create_app()
    app.config['TESTING'] = True
    app.config['WTF_CSRF_ENABLED'] = False
    with app.test_client() as client:
        with client.session_transaction() as sess:
            sess['user_id'] = 1
            sess['role'] = 'student'
        yield client


def test_fr21_generate_timetable_compact_strategy(client):
    sample_offerings = [
        {
            'offering_id': 1, 'course_code': 'CS101', 'title': 'Intro', 'credits': 3,
            'days': 'Mon,Wed', 'start_time': '09:00', 'end_time': '10:30', 'term': 'FALL'
        }
    ]
    with patch('models.student_models.StudentCourseModel.get_available_courses', return_value=sample_offerings):
        resp = client.post('/student/generate-timetable', data={
            'offering_ids': ['1'], 'term': 'FALL', 'strategy': 'compact'
        })
        assert resp.status_code == 200


def test_fr22_export_schedule_csv(client):
    sample_schedule = [
        {
            'course_code': 'CS101', 'title': 'Intro to CS', 'credits': 3,
            'days': 'Mon,Wed', 'start_time': '09:00', 'end_time': '10:30'
        }
    ]
    with patch('models.student_models.StudentCourseModel.get_student_saved_schedule', return_value=sample_schedule):
        resp = client.get('/student/schedule/export?term=FALL')
        assert resp.status_code == 200
        assert 'text/csv' in resp.content_type
        assert b'CS101' in resp.data
        assert b'Course Code,Title,Credits' in resp.data


def test_fr23_export_schedule_ics(client):
    sample_schedule = [
        {
            'course_code': 'CS101', 'title': 'Intro to CS', 'credits': 3,
            'days': 'Mon,Wed', 'start_time': '09:00', 'end_time': '10:30'
        }
    ]
    with patch('models.student_models.StudentCourseModel.get_student_saved_schedule', return_value=sample_schedule):
        resp = client.get('/student/schedule/export-ics?term=FALL')
        assert resp.status_code == 200
        assert 'text/calendar' in resp.content_type
        assert b'BEGIN:VCALENDAR' in resp.data
        assert b'SUMMARY:CS101 - Intro to CS' in resp.data


def test_fr24_schedule_summary_api(client):
    sample_schedule = [
        {'course_code': 'CS101', 'credits': 3, 'days': 'Mon,Wed'},
        {'course_code': 'MATH201', 'credits': 4, 'days': 'Tue,Thu'},
    ]
    with patch('models.student_models.StudentCourseModel.get_student_saved_schedule', return_value=sample_schedule):
        resp = client.get('/student/schedule/summary?term=FALL')
        assert resp.status_code == 200
        data = resp.get_json()
        assert data['course_count'] == 2
        assert data['total_credits'] == 7
        assert data['active_days_count'] == 4
        assert data['workload_status'] == 'Light'


def test_fr25_check_conflicts_api(client):
    resp_empty = client.post('/student/schedule/check-conflicts', data={})
    assert resp_empty.status_code == 200
    assert resp_empty.get_json()['has_conflict'] is False

    with patch('models.student_models.StudentCourseModel.get_offerings_by_ids', return_value=[]), \
         patch('models.student_models.StudentCourseModel.check_time_conflicts', return_value=(True, 'Conflict found')):
        resp = client.post('/student/schedule/check-conflicts', data={'offering_ids': ['1', '2']})
        assert resp.status_code == 200
        data = resp.get_json()
        assert data['has_conflict'] is True
        assert 'Conflict found' in data['message']
