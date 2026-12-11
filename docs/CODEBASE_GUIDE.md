# Codebase Guide

Quick reference for how the CSCI 380 Attendance Tracker is organized and what each file does.

## Folder layout

- `Database/` has the MySQL schema scripts, migrations, and the BCrypt password migration script.
- `QR/` handles QR badge creation and OpenCV webcam scanning.
- `Interface/` contains the database layer, stylesheet, custom `QPainter` charts, and PyQt6 windows.
- `tests/` holds the `unittest` suite that runs against the local MySQL database.

## Database (`Database/`)

### `Database/Attendance Tracker.sql`
Creates the `Attandance_Tracker` schema and the base tables (`Students`, `Professors`, `Registrar`, `Classes`, `Attandance`), then inserts 7 sample rows for students, professors, registrars, and classes.

### `Database/Registrar Migration.sql`
Adds the `StudentClasses` join table for class enrollments, adds `class_id` and `attendance_date` (with an index) to `Attandance`, and seeds initial enrollments plus today's attendance rows.

### `Database/Security_And_Audit_Migration.sql`
Adds `student_password` to `Students`, adds the `status` ENUM (`Present`, `Absent`, `Tardy`, `Excused`), and puts a unique constraint (`uq_attendance_daily`) on `(student_id, class_id, attendance_date)` to stop duplicate check-ins on the same day. It also creates `Audit_Logs` for tracking manual status edits and sets up the `attendance_app` MySQL user with `SELECT` and `INSERT` only on `Audit_Logs` so audit records can't be modified or deleted by the app.

### `Database/Excusal_Migration.sql`
Creates the `Excusal_Requests` table linking student absence/tardy requests to `Attandance`, `Students`, and `Classes`, with a unique key on `log_id` so a record can only be contested once. Also grants `attendance_app` access to the table.

### `Database/migrate_passwords.py`
Converts any plaintext or old Argon2 passwords in MySQL to BCrypt (`$2b$`) hashes.
- `hash_pw(plain_text)` generates a salted BCrypt hash string.
- `migrate_table(cursor, table, id_col, pw_col, default_pw)` scans a table and hashes any password that doesn't already start with `$2`.
- `main()` connects with `.env` settings and runs `migrate_table` on `Students`, `Professors`, and `Registrar`.

## QR helpers (`QR/`)

### `QR/qr_generator.py`
Creates and parses student QR payloads and converts QR images for PyQt6.
- `create_student_qr_data(student_id, student_name)` validates both inputs and returns `"STUDENT:<id>:<name>"`.
- `parse_student_qr_data(raw_text)` splits a scanned string into `{"student_id": int, "student_name": str}`, or returns `None` if it doesn't match the expected format.
- `generate_qr_image(data_text, save_path="")` builds a `PIL.Image` with `qrcode.make()` and optionally writes it to disk.
- `pil_image_to_qpixmap(pil_img)` turns a `PIL.Image` into a `QPixmap` through an in-memory PNG buffer.

### `QR/qr_scanner.py`
Reads QR codes from webcam frames and throttles repeated scans.
- `scan_frame(frame)` calls OpenCV's `QRCodeDetector.detectAndDecode(frame)` and returns `(decoded_text, points)`.
- `draw_qr_box(frame, points)` draws a green outline around a detected QR code on the camera preview.
- `ScanCooldown` tracks the last scan time per student ID so `can_scan(student_id)` only returns `True` once every 3 seconds per student.

## Data layer and styling (`Interface/`)

### `Interface/DatabaseConnection.py`
Handles auth, attendance queries, QR check-ins, excusal requests, audit logs, and CSV/Excel exports. All SQL statements use `%s` parameters.
- `get_connection()` reads `.env` and returns a MySQL connection, reconnecting automatically if the connection dropped.
- `hash_password(plain_password)` and `verify_password(stored_hash, plain_password)` wrap BCrypt hashing and verification.
- `check_credentials(username, password, role)` looks up the user in `Students`, `Professors`, or `Registrar`, verifies the BCrypt hash, and returns `{"user_id", "name", "role"}` or `None`.
- `get_all_demo_accounts()` fetches seeded accounts from MySQL to populate the login cheat sheet.
- `get_student_attendance(student_id)` joins `Attandance`, `Classes`, and `Excusal_Requests` for a student's history.
- `get_attendance_stats(records)` counts `Present` (including `Excused`), `Tardy` (weighted `0.5`), and `Absent`, computes `rate_pct`, and sets `low_flag` when under `75.0%`.
- `get_student_class_breakdown(records)` groups records by class name for the bar chart.
- `submit_excusal_request(log_id, student_id, class_id, reason_category, explanation)` checks that an explanation was entered and no request already exists for `log_id`, then inserts a `Pending` request.
- `get_professor_classes(professor_id)` returns the classes assigned to a professor.
- `get_class_roster(class_id, target_date=None)` returns enrolled students and their status for a given date (`Unmarked` if no row exists).
- `get_professor_excusal_inbox(professor_id)` lists `Pending` excusal requests for a professor's classes.
- `resolve_excusal_request(request_id, professor_id, approve)` sets the request to `Approved` or `Denied`. Approving updates `Attandance.status` to `Excused` and writes a row to `Audit_Logs`.
- `record_qr_checkin(student_id, class_id, target_date=None)` checks enrollment and makes sure the student hasn't already checked in that day before inserting a `Present` row.
- `save_attendance_status(student_id, class_id, new_status, actor_id, actor_role, target_date=None)` inserts a new attendance row or updates an existing one and logs `old_status -> new_status` in `Audit_Logs`.
- `get_class_summary()` calculates total records, present count, attendance percentage, and `low_flag` per class.
- `get_audit_logs(limit=200)` returns recent `Audit_Logs` rows.
- `export_to_file(rows, file_path)` writes a list of dicts to `.csv` or `.xlsx` via `pandas.DataFrame`.

### `Interface/RegistrarData.py`
Holds the SQL queries used by the Registrar page:
- `search_people(role_type, search_text="")` searches `Students` or `Professors` by ID, name, or email.
- `get_all_professors()` and `get_all_classes()` load dropdown and table data.
- `get_student_enrollments(student_id)`, `enroll_student(student_id, class_id)`, and `unenroll_student(student_id, class_id)` manage rows in `StudentClasses`.
- `create_class(name, level, size, professor_id)` inserts a new class.
- `create_student_account(name, email, grade_level, password)` and `create_professor_account(name, email, department, password)` create new accounts with BCrypt-hashed passwords.

### `Interface/Theme.py`
Stores `DARK_THEME_QSS`, the PyQt6 stylesheet applied to the app (`#0f172a` background, `#1e293b` cards, blue/green/red buttons, `14px` body font, `24px` titles).

### `Interface/Charts.py`
Custom `QPainter` widgets used on the Student page so charts render without matplotlib.
- `DonutChartWidget` draws the overall attendance ring, percentage label, and session count (`set_data()` updates values and triggers a repaint).
- `ClassBarChartWidget` draws horizontal rounded bars for each class, green at `>= 75%` and red below `75%`.

## PyQt6 windows (`Interface/`)

### `Interface/GUI.py`
App entry point and page router.
- `RolePage` shows the Student, Professor, and Admin buttons and emits `role_selected`.
- `LoginPage` pairs the login form with a scrollable Demo Login Cheat Sheet. `set_role()` resets the form for the chosen role, `load_cheat_sheet()` renders Copy and Fill Login buttons, and `attempt_login()` checks credentials via `check_credentials()`.
- `MainWindow` holds all 5 views in a `QStackedWidget` (`show_roles()`, `show_login()`, `show_dashboard(user)`) and stops the webcam in `closeEvent()`.

### `Interface/StudentPage.py`
Student dashboard with charts, QR badge, and excusal submissions.
- `setup_ui()`, `make_header()`, `make_top_cards()`, and `make_history_card()` build the layout.
- `load_student(student_id, student_name)` loads the student's records and builds their QR code.
- `load_attendance()` updates both charts, toggles the `< 75%` warning, fills the history table, and adds a Contest button on uncontested `Absent` or `Tardy` rows.
- `open_contest_dialog(record)` collects a reason category and explanation and calls `submit_excusal_request()`.
- `make_qr_badge()`, `open_large_qr()`, and `save_qr()` render the badge, open an enlarged white-bordered popup for phone cameras, and save to `.png`.

### `Interface/ProfessorPage.py`
Professor dashboard for roll call, live QR check-in, and excusal review.
- `setup_ui()`, `make_header()`, `make_controls()`, and `make_main_columns()` build the toolbar and 3-column view (roster, camera, inbox).
- `load_professor(professor_id, professor_name)` loads the professor's classes, roster, and pending inbox items.
- `refresh_roster()`, `make_status_dropdown()`, and `on_status_changed()` render the roster and save status changes through `save_attendance_status()`.
- `refresh_inbox()` and `handle_excusal(request_id, approve)` display pending student requests with Approve (Excused) and Deny actions.
- `start_camera()`, `stop_camera()`, `read_camera_frame()`, and `handle_qr_scan()` poll OpenCV every `30ms`, enforce the 3-second cooldown, and record check-ins via `record_qr_checkin()`.
- `export_roster()` saves the current class and date roster to `.csv` or `.xlsx`. `handle_logout()` stops the camera before returning to the role picker.

### `Interface/RegistrarPage.py`
Admin dashboard split into three tabs: Students & Schedules, Classes & Rosters, and Oversight & Audit Logs.
- `load_dashboard(username)` and `refresh_all()` populate all tabs.
- `refresh_people()`, `on_person_clicked()`, `refresh_student_schedule()`, `handle_enroll()`, and `handle_unenroll()` manage student search and class enrollments.
- `refresh_classes()` and `on_class_clicked()` list all classes and show today's roster for the selected class.
- `refresh_oversight()` loads the class attendance summary (flagging classes under `75%`) and the read-only `Audit_Logs` table.
- `open_create_class_dialog()`, `open_add_student_dialog()`, and `open_add_professor_dialog()` handle adding classes and accounts.
- `export_master_report()` exports class summaries to `.csv` or `.xlsx`.

## Tests (`tests/test_attendance.py`)

Contains 10 `unittest` cases against live MySQL: BCrypt logins for all three roles, SQL injection blocking, attendance stats and class breakdowns, QR encoding and 3-second cooldown, enrollment and duplicate check-in checks, manual status edits writing to `Audit_Logs`, excusal submission and approval, Registrar enroll/unenroll, `Audit_Logs` delete protection for `attendance_app`, and Pandas CSV/Excel exports.
