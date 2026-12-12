"""FR-12: backtracking generation of conflict-free schedules (one section per course)."""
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

class TimetableGenerator:
    @staticmethod
    def generate_schedules(offerings):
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
