"""FR-12: backtracking generation of conflict-free schedules (one section per course).
Implements the Strategy Pattern for pluggable schedule generation/ranking algorithms.
"""
from abc import ABC, abstractmethod

MAX_RESULTS = 20


def overlaps(a, b):
    if a["term"] != b["term"]:
        return False
    if not set(a["days"].split(",")) & set(b["days"].split(",")):
        return False
    return a["start_time"] < b["end_time"] and b["start_time"] < a["end_time"]


def find_conflict(offerings):
    offerings = list(offerings)
    for i, a in enumerate(offerings):
        for b in offerings[i + 1:]:
            if overlaps(a, b):
                return a, b
    return None


class TimetableStrategy(ABC):
    """Abstract Strategy interface for timetable generation."""

    @abstractmethod
    def generate(self, offerings):
        pass


class BacktrackingStrategy(TimetableStrategy):
    """Default Strategy: generates conflict-free schedules using backtracking."""

    def generate(self, offerings):
        groups = {}
        for o in offerings:
            groups.setdefault(o["course_code"], []).append(dict(o))
        lists = list(groups.values())
        results = []

        def backtrack(i, chosen):
            if len(results) >= MAX_RESULTS:
                return
            if i == len(lists):
                results.append(list(chosen))
                return
            for section in lists[i]:
                if all(not overlaps(section, c) for c in chosen):
                    chosen.append(section)
                    backtrack(i + 1, chosen)
                    chosen.pop()

        if lists:
            backtrack(0, [])
        return results


class CompactScheduleStrategy(BacktrackingStrategy):
    """Alternative Strategy: prefers schedules with fewer active days per week."""

    def generate(self, offerings):
        schedules = super().generate(offerings)

        def count_days(schedule):
            days = set()
            for o in schedule:
                for d in o["days"].split(","):
                    if d.strip():
                        days.add(d.strip())
            return len(days)

        return sorted(schedules, key=count_days)


class TimetableGenerator:
    """Context class that delegates schedule generation to a TimetableStrategy."""

    def __init__(self, strategy=None):
        self.strategy = strategy or BacktrackingStrategy()

    def set_strategy(self, strategy):
        self.strategy = strategy

    def run(self, offerings):
        return self.strategy.generate(offerings)

    @staticmethod
    def generate_schedules(offerings, strategy=None):
        generator = TimetableGenerator(strategy or BacktrackingStrategy())
        return generator.run(offerings)
