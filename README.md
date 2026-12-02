# University Registration System

**B.Tech CSE-AI (RTU Kota) — Software Engineering Project**

A web-based **University Registration System** built with **Python, Flask, SQLite (`sqlite3`), HTML/CSS, and Jinja2 templates**. It enables students to sign up, manage their profiles, browse courses with live seat availability, submit course registrations, and track approval status, while administrators manage courses, search students/registrations, and approve or reject requests.

---

## Tech Stack

- **Backend:** Python 3, Flask (Blueprints, Sessions, Flash notifications)
- **Database:** SQLite (`sqlite3` with `PRAGMA foreign_keys = ON` and parameterized queries)
- **Frontend:** HTML5, CSS3, Jinja2 templates (clean, responsive, zero external JS/CSS frameworks)
- **Security:** Password hashing via `werkzeug.security` (`generate_password_hash` / `check_password_hash`) and server-side role-based access control (`@login_required`, `@role_required`)
- **Testing:** `pytest`

---

## Project Structure

```text
SE Project/
├── app.py                      # Flask application factory & error handlers (403, 404)
├── config.py                   # Secret key & SQLite database path configuration
├── requirements.txt            # Python dependencies (Flask, Werkzeug, pytest)
├── README.md                   # Documentation, Mermaid diagrams, test plan & setup guide
├── database/
│   ├── schema.sql              # SQLite schema with PK, FK, UNIQUE & CHECK constraints
│   ├── db.py                   # SQLite connection & transaction context manager
│   ├── seed.py                 # Seeds admin, demo students, courses & sample registrations
│   └── university.db           # SQLite database file (created on init/seed)
├── models/
│   ├── user_model.py           # User authentication & account queries
│   ├── student_model.py        # Student profile CRUD & admin search/filter
│   ├── course_model.py         # Course/Programme CRUD & availability filtering
│   └── registration_model.py   # Registration submission, duplicate check & seat updates
├── routes/
│   ├── auth_routes.py          # /login, /signup, /logout & RBAC decorators
│   ├── student_routes.py       # /student/* portal routes
│   └── admin_routes.py         # /admin/* portal routes
├── utils/
│   └── validators.py           # Server-side input validation helpers
├── templates/                  # Jinja2 HTML templates (base, auth, student, admin, errors)
├── static/css/style.css        # Responsive stylesheet
└── tests/test_app.py           # Automated pytest suite (10 test cases)
```

---

## Setup & Run Instructions

### 1. Create and Activate Virtual Environment
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install Dependencies
```powershell
pip install -r requirements.txt
```

### 3. Initialize and Seed the Database
```powershell
python -m database.seed --reset
```
*(Run without `--reset` if you only want to seed an empty database without overwriting existing data.)*

### 4. Run the Application
```powershell
python app.py
```
Open **`http://127.0.0.1:5000`** in your browser.

### 5. Run Automated Tests
```powershell
pytest -v
```

### Seeded Demo Credentials
| Role | Login ID | Password |
| :--- | :--- | :--- |
| **Administrator** | `admin` | `Admin@123` |
| **Student 1** | `23RTU001` | `Student@123` |
| **Student 2** | `23RTU002` | `Student@123` |
| **Student 3** | `23RTU003` | `Student@123` |

---

## System Diagrams (Mermaid)

### 1. System Workflow Diagram
```mermaid
flowchart LR
    U1["Student / Administrator"] -->|"HTTP Request (Forms & Actions)"| UI["Registration Interface (Flask Routes & Jinja2 Templates)"]
    UI -->|"Form Data & Session Context"| VAL["Validation & Registration Module (validators.py, auth_routes.py, models)"]
    VAL -->|"Role / Input / Seat / Duplicate Checks"| DB[("SQLite Database (users, students, courses, registrations)")]
    DB -->|"Query Results / Integrity Constraints"| VAL
    VAL -->|"Flash Notifications & Status"| UI
    UI -->|"Rendered HTML Response"| U1
```

### 2. Entity-Relationship (ER) Diagram
```mermaid
erDiagram
    USERS ||--o| STUDENTS : "has profile"
    COURSES ||--o{ STUDENTS : "primary programme"
    STUDENTS ||--o{ REGISTRATIONS : "submits"
    COURSES ||--o{ REGISTRATIONS : "receives"

    USERS {
        int user_id PK
        string login_identifier UK
        string password_hash
        string role
    }

    STUDENTS {
        int student_id PK
        int user_id FK
        string name
        string email UK
        string phone
        string date_of_birth
        int programme_id FK
    }

    COURSES {
        int course_id PK
        string title
        string department
        int semester
        int available_seats
        string eligibility
    }

    REGISTRATIONS {
        int registration_id PK
        int student_id FK
        int course_id FK
        string submission_date
        string status
    }
```

### 3. Use-Case Diagram
```mermaid
flowchart LR
    Student(["Student"])
    Admin(["Administrator"])

    subgraph URS["University Registration System"]
        UC1["Sign Up & Log In"]
        UC2["Create / Edit Own Profile"]
        UC3["Browse Courses & Check Seats"]
        UC4["Register for Course"]
        UC5["View Own Registration Status"]
        UC6["Manage Courses (Add / Edit / Delete)"]
        UC7["Search & Filter Students"]
        UC8["Review & Approve / Reject Registrations"]
    end

    Student --> UC1
    Student --> UC2
    Student --> UC3
    Student --> UC4
    Student --> UC5

    Admin --> UC1
    Admin --> UC6
    Admin --> UC7
    Admin --> UC8
```

---

## Test Plan Table

All test cases below are automated in [tests/test_app.py](file:///c:/Users/audic/OneDrive/Desktop/SE%20Project/tests/test_app.py) and executed with `pytest -v` (`10 passed`).

| Test ID | Category | Test Case Description | Expected Result | Actual Result | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-01** | Input Validation | Submit student signup with invalid email, 5-digit phone, and short/mismatched password | HTTP `400`; server returns validation error flash messages | Returned HTTP `400` with email, phone, and password error messages | **Pass** |
| **TC-02** | Input Validation | Submit student profile update with a future Date of Birth (`2099-01-01`) | HTTP `400`; rejected with past-date error | Returned HTTP `400` with `"Date of birth must be in the past."` | **Pass** |
| **TC-03** | Input Validation | Admin adds course with semester `9` and available seats `-5` | HTTP `400`; rejected with semester range and non-negative seat errors | Returned HTTP `400` with both validation errors | **Pass** |
| **TC-04** | Duplicate Prevention | Sign up using an already registered `login_identifier` (`23RTU001`) or email | HTTP `400`; account creation blocked with duplicate warnings | Returned HTTP `400` with duplicate ID and email messages | **Pass** |
| **TC-05** | Duplicate Prevention | Student submits registration for a course they already registered for | HTTP `400` & model returns `(False, ...)`; duplicate row prevented | Blocked at both route (`400`) and model (`ok=False`) levels | **Pass** |
| **TC-06** | Seat Availability | Student tries to register for a course with `available_seats = 0` | HTTP `400`; blocked with `"no available seats left"` message | Returned HTTP `400` with `"no available seats left"` | **Pass** |
| **TC-07** | CRUD (Student) | Logged-in student updates profile and registers for an open course | Profile updates cleanly; new registration saved with status `Pending` | Returned HTTP `200`; profile updated and registration listed as `Pending` | **Pass** |
| **TC-08** | CRUD (Admin) | Admin adds a course, edits it, approves/rejects a registration, and deletes the course | Course CRUD succeeds; approval decrements seats by 1 and rejection restores seat | Course created/edited/deleted; seats decremented (`-1`) on approve and restored on reject | **Pass** |
| **TC-09** | Access Control | Unauthenticated user, student visiting `/admin/*`, and admin visiting `/student/*`; student isolation check | Unauthenticated redirected (`302`); cross-role blocked (`403`); other students' data hidden | Unauthenticated got `302`; student got `403` on admin routes & saw no other student rows; admin got `403` on student routes | **Pass** |
| **TC-10** | Usability | Invalid login shows friendly error; unknown URL shows custom 404; course filter returns matching courses | HTTP `401` with clear alert on bad login; HTTP `404` page; HTTP `200` filtered list | Returned `401` with friendly alert, custom `404` page, and filtered `200` course results | **Pass** |

---

## Future Enhancements

Per the project synopsis, the following modules are outside the current scope and planned for future releases:
1. **Email / SMS Notifications:** Automated alerts to students upon registration submission, approval, or rejection.
2. **Online Fee Payment Integration:** Semester/course fee calculation and payment gateway verification before final enrollment.
3. **Timetable Integration:** Automatic clash detection and personalized class schedule generation after course approval.
4. **Report Generation:** Exportable PDF/CSV registration summaries, seat-utilization reports, and student rosters for departments.
5. **Automated Database Backups:** Scheduled backup and restore utilities for the SQLite database.
