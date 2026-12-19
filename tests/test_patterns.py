from src.db import DatabaseManager, db_manager
from src.models.timetable_generator import (
    BacktrackingStrategy,
    CompactScheduleStrategy,
    TimetableGenerator,
)


def test_database_manager_is_singleton():
    instance1 = DatabaseManager()
    instance2 = DatabaseManager()
    assert instance1 is instance2
    assert instance1 is db_manager


def test_timetable_generator_strategy_switching():
    offerings = [
        {"course_code": "CS101", "term": "Fall 2026", "days": "Mon,Wed", "start_time": "09:00", "end_time": "10:30"},
        {"course_code": "CS102", "term": "Fall 2026", "days": "Tue,Thu", "start_time": "09:00", "end_time": "10:30"},
        {"course_code": "CS102", "term": "Fall 2026", "days": "Mon,Wed", "start_time": "11:00", "end_time": "12:30"},
    ]

    # Default strategy (BacktrackingStrategy)
    gen = TimetableGenerator()
    assert isinstance(gen.strategy, BacktrackingStrategy)
    default_results = gen.run(offerings)
    assert len(default_results) == 2

    # Switch to CompactScheduleStrategy (prefers fewer active days: Mon,Wed = 2 days vs 4 days)
    gen.set_strategy(CompactScheduleStrategy())
    compact_results = gen.run(offerings)
    assert len(compact_results) == 2

    def count_days(schedule):
        days = set()
        for o in schedule:
            for d in o["days"].split(","):
                if d.strip():
                    days.add(d.strip())
        return len(days)

    assert count_days(compact_results[0]) <= count_days(compact_results[1])
    assert count_days(compact_results[0]) == 2
