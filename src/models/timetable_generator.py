from datetime import datetime

class TimetableGenerator:
    @staticmethod
    def parse_time(time_str):
        """تحويل وقت السلسلة النصية HH:MM إلى كائن time للتطابق"""
        return datetime.strptime(time_str.strip(), "%H:%M").time()

    @staticmethod
    def is_time_overlapping(offering1, offering2):
        """
        التحقق من وجود تعارض زمني بين سكشنين:
        يكون هناك تعارض إذا اشتركا في يوم واحد على الأقل وتداخل الوقت.
        """
        days1 = set(offering1['days'].split(','))
        days2 = set(offering2['days'].split(','))

        # إذا لم يجمعهما أي يوم مشترَك، لا يوجد تعارض
        if not (days1 & days2):
            return False

        start1 = TimetableGenerator.parse_time(offering1['start_time'])
        end1 = TimetableGenerator.parse_time(offering1['end_time'])
        start2 = TimetableGenerator.parse_time(offering2['start_time'])
        end2 = TimetableGenerator.parse_time(offering2['end_time'])

        # شرط عدم التداخل: الأول ينهي قبل بداية الثاني أو الثاني ينهي قبل بداية الأول
        return not (end1 <= start2 or end2 <= start1)

    @classmethod
    def generate_schedules(cls, selected_offerings):
        """
        توليد الجداول الممكنة الخالية من التعارض الزمني من قائمة السكاشن المحددة.
        """
        # تجميع السكاشن حسب كود المادة
        courses_map = {}
        for off in selected_offerings:
            code = off['course_code']
            if code not in courses_map:
                courses_map[code] = []
            courses_map[code].append(off)

        valid_schedules = []
        course_codes = list(courses_map.keys())

        def backtrack(index, current_schedule):
            if index == len(course_codes):
                valid_schedules.append(list(current_schedule))
                return

            current_code = course_codes[index]
            for offering in courses_map[current_code]:
                # التحقق من عدم التعارض مع السكاشن المضافة حالياً
                conflict = False
                for existing in current_schedule:
                    if cls.is_time_overlapping(offering, existing):
                        conflict = True
                        break

                if not conflict:
                    current_schedule.append(offering)
                    backtrack(index + 1, current_schedule)
                    current_schedule.pop()

        backtrack(0, [])
        return valid_schedules