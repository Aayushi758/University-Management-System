"""Seed script to populate sample courses, an admin account, and demo students.

Run from the project root:
    python -m database.seed
Use --reset to drop and recreate the database before seeding:
    python -m database.seed --reset
"""

import argparse
import os

from config import Config
from database.db import get_connection, init_db
from models.course_model import create_course
from models.registration_model import create_registration, update_registration_status
from models.student_model import create_student
from models.user_model import create_user


SAMPLE_COURSES = [
    {
        "title": "B.Tech CSE (AI) - Machine Learning",
        "department": "CSE-AI",
        "semester": 5,
        "available_seats": 30,
        "eligibility": "Min 60% in Sem 1-4; Python & Linear Algebra completed",
    },
    {
        "title": "B.Tech CSE (AI) - Deep Learning & Neural Networks",
        "department": "CSE-AI",
        "semester": 6,
        "available_seats": 25,
        "eligibility": "Machine Learning prerequisite; CGPA >= 6.5",
    },
    {
        "title": "B.Tech CSE (AI) - Natural Language Processing",
        "department": "CSE-AI",
        "semester": 7,
        "available_seats": 1,
        "eligibility": "B.Tech CSE-AI Sem 6 pass with no active backlogs",
    },
    {
        "title": "B.Tech CSE - Database Management Systems",
        "department": "CSE",
        "semester": 4,
        "available_seats": 40,
        "eligibility": "Data Structures & Algorithms completed",
    },
    {
        "title": "B.Tech CSE - Software Engineering",
        "department": "CSE",
        "semester": 5,
        "available_seats": 35,
        "eligibility": "Object-Oriented Programming completed",
    },
    {
        "title": "Open Elective - Quantum Computing Basics",
        "department": "AI & Data Science",
        "semester": 6,
        "available_seats": 0,
        "eligibility": "Open to all B.Tech students (Seats currently full)",
    },
]

DEMO_STUDENTS = [
    {
        "login_identifier": "23RTU001",
        "password": "Student@123",
        "name": "Aarav Sharma",
        "email": "aarav.sharma@rtu.ac.in",
        "phone": "9876543210",
        "date_of_birth": "2004-08-15",
        "programme_index": 0,
    },
    {
        "login_identifier": "23RTU002",
        "password": "Student@123",
        "name": "Priya Rathore",
        "email": "priya.rathore@rtu.ac.in",
        "phone": "9876501234",
        "date_of_birth": "2004-11-22",
        "programme_index": 1,
    },
    {
        "login_identifier": "23RTU003",
        "password": "Student@123",
        "name": "Rohan Verma",
        "email": "rohan.verma@rtu.ac.in",
        "phone": "9829011223",
        "date_of_birth": "2005-02-10",
        "programme_index": 3,
    },
]


def seed_database(db_path=None, reset=False):
    """Initialize tables and insert sample data if the database is empty."""
    target_path = db_path or Config.DATABASE_PATH

    if reset and os.path.exists(target_path):
        os.remove(target_path)

    init_db(target_path)

    conn = get_connection(target_path)
    try:
        existing_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    finally:
        conn.close()

    if existing_users > 0:
        return False

    # 1. Create Administrator account
    create_user("admin", "Admin@123", role="admin", db_path=target_path)

    # 2. Create sample courses
    course_ids = []
    for course in SAMPLE_COURSES:
        cid = create_course(
            title=course["title"],
            department=course["department"],
            semester=course["semester"],
            available_seats=course["available_seats"],
            eligibility=course["eligibility"],
            db_path=target_path,
        )
        course_ids.append(cid)

    # 3. Create demo student accounts and profiles
    student_ids = []
    for student in DEMO_STUDENTS:
        uid = create_user(
            student["login_identifier"],
            student["password"],
            role="student",
            db_path=target_path,
        )
        sid = create_student(
            user_id=uid,
            name=student["name"],
            email=student["email"],
            phone=student["phone"],
            date_of_birth=student["date_of_birth"],
            programme_id=course_ids[student["programme_index"]],
            db_path=target_path,
        )
        student_ids.append(sid)

    # 4. Create sample registrations (Pending and Approved)
    _, _, reg1 = create_registration(student_ids[0], course_ids[0], db_path=target_path)
    update_registration_status(reg1, "Approved", db_path=target_path)

    create_registration(student_ids[0], course_ids[4], db_path=target_path)
    create_registration(student_ids[1], course_ids[1], db_path=target_path)

    _, _, reg4 = create_registration(student_ids[2], course_ids[3], db_path=target_path)
    update_registration_status(reg4, "Rejected", db_path=target_path)

    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed the University Registration database.")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Delete existing database file and re-seed from scratch.",
    )
    args = parser.parse_args()

    seeded = seed_database(reset=args.reset)
    if seeded:
        print("Database initialized and seeded successfully!")
        print("Admin Login   -> username: admin     | password: Admin@123")
        print("Student Login -> username: 23RTU001  | password: Student@123")
        print("Student Login -> username: 23RTU002  | password: Student@123")
        print("Student Login -> username: 23RTU003  | password: Student@123")
    else:
        print("Database already contains data. Run with --reset to recreate it.")
