PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    university_id TEXT UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('student', 'admin', 'instructor')),
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'pending', 'rejected')),
    department TEXT,
    security_question TEXT,
    security_answer TEXT
);

CREATE TABLE IF NOT EXISTS courses (
    code TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    credits INTEGER NOT NULL CHECK (credits >= 1),
    department TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS offerings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_code TEXT NOT NULL,
    section TEXT NOT NULL,
    term TEXT NOT NULL,
    days TEXT NOT NULL,
    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL,
    capacity INTEGER NOT NULL CHECK (capacity >= 0),
    instructor_id INTEGER,
    FOREIGN KEY (course_code) REFERENCES courses(code) ON DELETE RESTRICT,
     FOREIGN KEY (instructor_id) REFERENCES users(id) ON DELETE SET NULL,
    UNIQUE(course_code, section, term) -- Prevents duplicate course offerings
);

CREATE TABLE IF NOT EXISTS prerequisites (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_code TEXT NOT NULL,
    prereq_code TEXT NOT NULL,
    UNIQUE(course_code, prereq_code),
    FOREIGN KEY (course_code) REFERENCES courses(code) ON DELETE CASCADE,
    FOREIGN KEY (prereq_code) REFERENCES courses(code) ON DELETE RESTRICT
);

-- 3. Student Schedules Table
CREATE TABLE IF NOT EXISTS student_schedules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    offering_id INTEGER NOT NULL REFERENCES offerings(id) ON DELETE CASCADE,
    grade TEXT NOT NULL DEFAULT 'N/A',
    UNIQUE (user_id, offering_id)
);