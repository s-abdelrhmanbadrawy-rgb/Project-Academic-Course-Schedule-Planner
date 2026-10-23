-- تفعيل حماية العلاقات والـ Foreign Keys
PRAGMA foreign_keys = ON;

-- 1. جدول الكورسات Courses
CREATE TABLE IF NOT EXISTS courses (
    code TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    credits INTEGER NOT NULL CHECK (credits >= 1),
    department TEXT NOT NULL
);

-- 2. جدول العروض Offerings
CREATE TABLE IF NOT EXISTS offerings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_code TEXT NOT NULL,
    section TEXT NOT NULL,
    term TEXT NOT NULL,
    days TEXT NOT NULL,
    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL,
    capacity INTEGER NOT NULL CHECK (capacity >= 0),
    FOREIGN KEY (course_code) REFERENCES courses(code) ON DELETE RESTRICT
);

-- 3. جدول المتطلبات السابقة Prerequisites
CREATE TABLE IF NOT EXISTS prerequisites (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_code TEXT NOT NULL,
    prereq_code TEXT NOT NULL,
    UNIQUE(course_code, prereq_code),
    FOREIGN KEY (course_code) REFERENCES courses(code) ON DELETE CASCADE,
    FOREIGN KEY (prereq_code) REFERENCES courses(code) ON DELETE RESTRICT
);