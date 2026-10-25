# seed_offerings.py
import random
from db import get_db_connection

DAYS_OPTIONS = ["Sun,Tue", "Mon,Wed", "Sat,Thu"]
TIMES_OPTIONS = [
    ("08:30", "10:00"),
    ("10:00", "11:30"),
    ("11:30", "13:00"),
    ("13:00", "14:30"),
    ("14:30", "16:00")
]
TERMS = ["FALL", "SPRING", "SUMMER"]

def auto_populate_offerings():
    conn = get_db_connection()
    try:
        # جلب جميع الكورسات
        courses = conn.execute("SELECT code FROM courses").fetchall()
        # جلب جميع المحاضرين/الدكاترة
        instructors = conn.execute("SELECT id FROM users WHERE role = 'instructor'").fetchall()
        instructor_ids = [inst['id'] for inst in instructors] if instructors else [None]

        if not courses:
            print("No courses found in database.")
            return

        added_count = 0
        for idx, course in enumerate(courses):
            code = course['code']
            
            # التحقق هل الكورس له طرح (Offering) مسبقاً أم لا
            existing = conn.execute("SELECT id FROM offerings WHERE course_code = ?", (code,)).fetchone()
            if not existing:
                # توزيع الترمات: نص الكورسات Fall، ونصها Spring، وقليل منها Summer
                if idx % 3 == 0:
                    term = "FALL"
                elif idx % 3 == 1:
                    term = "SPRING"
                else:
                    term = "SUMMER"

                days = random.choice(DAYS_OPTIONS)
                start_t, end_t = random.choice(TIMES_OPTIONS)
                inst_id = random.choice(instructor_ids)

                conn.execute("""
                    INSERT INTO offerings (course_code, section, term, days, start_time, end_time, capacity, instructor_id)
                    VALUES (?, 1, ?, ?, ?, ?, 30, ?)
                """, (code, term, days, start_t, end_t, inst_id))
                added_count += 1

        conn.commit()
        print(f"Successfully auto-populated {added_count} course offerings across Fall, Spring, and Summer!")
    except Exception as e:
        print(f"Error seeding offerings: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    auto_populate_offerings()