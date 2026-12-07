# CSCI 380 Attendance Tracker: Codebase Guide

This guide walks through every script and function in the project in plain language so anyone on the team can follow how the app works from database to UI.

---

## High-Level Architecture

The project is split into four folders:
1. `Database/` - MySQL schema scripts, migrations, and the BCrypt password migration script.
2. `QR/` - QR code badge generation and OpenCV webcam scanning helpers.
3. `Interface/` - Database access layer, dark theme styling, custom `QPainter` charts, and PyQt6 windows for each role.
4. `tests/` - Live MySQL and logic unit tests using Python's built-in `unittest`.

---

## 1. Database Scripts (`Database/`)

### `Database/Attendance Tracker.sql`
Creates the `Attandance_Tracker` database and the original five tables (`Students`, `Professors`, `Registrar`, `Classes`, `Attandance`), then seeds 7 demo students, 7 professors, 7 registrars, and 7 classes.

### `Database/Registrar Migration.sql`
Adds the `StudentClasses` join table so students can be enrolled in specific classes, adds `class_id` and `attendance_date` columns (plus an index) to `Attandance`, and seeds sample enrollments and today's attendance rows.

### `Database/Security_And_Audit_Migration.sql`
Locks down the database:
- Adds `student_password` to `Students`.
- Adds a `status` ENUM (`Present`, `Absent`, `Tardy`, `Excused`) and a unique daily constraint `uq_attendance_daily` on `(student_id, class_id, attendance_date)` so a student cannot be marked twice for the same class on the same day.
- Creates `Audit_Logs` to record every manual status change (`log_id`, `student_id`, `actor_user_id`, `actor_role`, `old_status`, `new_status`, `changed_at`).
- Creates the restricted `attendance_app` MySQL user, giving it `SELECT` and `INSERT` only on `Audit_Logs` so the app can never update or delete audit history.

### `Database/Excusal_Migration.sql`
Creates `Excusal_Requests` to link student absence/tardy appeals to `Attandance`, `Students`, and `Classes` (with a unique key on `log_id` so each attendance record can only be contested once), and grants `attendance_app` access to it.

### `Database/migrate_passwords.py`
One-time setup script that converts any plaintext or legacy passwords in MySQL into BCrypt (`$2b$`) hashes.
- `hash_pw(plain_text)`: Generates a random salt with `bcrypt.gensalt()` and returns a UTF-8 BCrypt hash string.
- `migrate_table(cursor, table, id_col, pw_col, default_pw)`: Loops through a table and hashes any password that does not already start with `$2`.
- `main()`: Connects to MySQL using `.env` and runs `migrate_table` across `Students`, `Professors`, and `Registrar`.

---

## 2. QR Utilities (`QR/`)

### `QR/qr_generator.py`
Handles building and decoding student QR badge strings and images.
- `create_student_qr_data(student_id, student_name)`: Validates the ID and name and returns `"STUDENT:<id>:<name>"`.
- `parse_student_qr_data(raw_text)`: Splits a scanned string and returns `{"student_id": int, "student_name": str}`, or `None` if the format is invalid.
- `generate_qr_image(data_text, save_path="")`: Uses `qrcode.make()` to build a `PIL.Image` and optionally saves it to disk.
- `pil_image_to_qpixmap(pil_img)`: Converts a `PIL.Image` into a PyQt6 `QPixmap` via an in-memory PNG buffer.

### `QR/qr_scanner.py`
Handles webcam QR detection and scan throttling.
- `scan_frame(frame)`: Runs OpenCV's `QRCodeDetector.detectAndDecode(frame)` and returns `(decoded_text, points)`.
- `draw_qr_box(frame, points)`: Draws a green polygon outline around any detected QR code on the live camera feed.
- `ScanCooldown.__init__(cooldown_seconds=3)`: Initializes the per-student timestamp dictionary.
- `ScanCooldown.can_scan(student_id)`: Returns `True` only if at least 3 seconds have passed since that student was last scanned.

---

## 3. Data & Styling Layer (`Interface/`)

### `Interface/DatabaseConnection.py`
Central data layer for authentication, student/professor/audit queries, QR check-ins, excusals, and Pandas exports. Every SQL query uses `%s` parameterization.
- `get_connection()`: Loads `.env` and returns an active MySQL connection, using `ping(reconnect=True)` to recover from idle timeouts.
- `hash_password(plain_password)`: Returns a salted BCrypt hash string.
- `verify_password(stored_hash, plain_password)`: Verifies a plaintext password against a stored `$2...` BCrypt hash.
- `check_credentials(username, password, role)`: Queries the matching role table (`Students`, `Professors`, or `Registrar`), checks the BCrypt hash, and returns `{"user_id", "name", "role"}` or `None`.
- `get_all_demo_accounts()`: Pulls all student, professor, and registrar logins from the DB to populate the Login Cheat Sheet.
- `get_student_attendance(student_id)`: Joins `Attandance`, `Classes`, and `Excusal_Requests` to get a student's history and any pending/resolved request status.
- `get_attendance_stats(records)`: Counts `Present` (including `Excused`), `Tardy` (weighted `0.5`), and `Absent`, computes `rate_pct`, and sets `low_flag` when below `75.0%`.
- `get_student_class_breakdown(records)`: Groups attendance records by class name and calculates per-class percentages for the bar chart.
- `submit_excusal_request(log_id, student_id, class_id, reason_category, explanation)`: Validates the explanation, checks for duplicate requests on the same `log_id`, and inserts a `Pending` row into `Excusal_Requests`.
- `get_professor_classes(professor_id)`: Returns classes taught by the logged-in professor.
- `get_class_roster(class_id, target_date=None)`: Left-joins `StudentClasses`, `Students`, and `Attandance` for a class and date (shows `Unmarked` if no row exists yet).
- `get_professor_excusal_inbox(professor_id)`: Fetches all `Pending` excusal requests for classes taught by that professor.
- `resolve_excusal_request(request_id, professor_id, approve)`: Marks the request `Approved` or `Denied`. If approved, updates `Attandance.status` to `Excused` and writes an entry to `Audit_Logs`.
- `record_qr_checkin(student_id, class_id, target_date=None)`: Verifies the student is enrolled in the class and hasn't checked in that day, then inserts a `Present` row.
- `save_attendance_status(student_id, class_id, new_status, actor_id, actor_role, target_date=None)`: Inserts a new attendance row if unmarked, or updates an existing row and logs `old_status -> new_status` into `Audit_Logs`.
- `get_class_summary()`: Aggregates `total_records`, `present_records`, `rate_pct`, and `low_flag` per class for Registrar oversight.
- `get_audit_logs(limit=200)`: Fetches the newest `Audit_Logs` entries.
- `export_to_file(rows, file_path)`: Exports a list of record dictionaries to `.csv` or `.xlsx` using `pandas.DataFrame`.

### `Interface/RegistrarData.py`
Keeps Registrar-specific SQL queries out of the UI file.
- `search_people(role_type, search_text="")`: Searches `Students` or `Professors` by ID, name, or email using `LIKE %s`.
- `get_all_professors()`: Returns all professors for dropdowns.
- `get_all_classes()`: Returns all classes joined with their assigned professor name.
- `get_student_enrollments(student_id)`: Lists every class a student is currently enrolled in.
- `enroll_student(student_id, class_id)`: Adds a row to `StudentClasses`.
- `unenroll_student(student_id, class_id)`: Removes a student from a class in `StudentClasses`.
- `create_class(name, level, size, professor_id)`: Inserts a new class into `Classes`.
- `create_student_account(name, email, grade_level, password)`: Creates a new student with a BCrypt-hashed password.
- `create_professor_account(name, email, department, password)`: Creates a new professor with a BCrypt-hashed password.

### `Interface/Theme.py`
Defines `DARK_THEME_QSS`, a global PyQt6 stylesheet with dark slate cards (`#1e293b`), deep navy backgrounds (`#0f172a`), blue/green/red action buttons, `14px` body text, and `24px` headings.

### `Interface/Charts.py`
Custom `QPainter` widgets so student graphs render natively without external plotting libraries.
- `DonutChartWidget.set_data(rate_pct, present_count, total_count)`: Updates the percentage ring values and triggers a repaint.
- `DonutChartWidget.paintEvent(event)`: Draws the gray background ring, green/red progress arc, centered percentage, and session count subtitle.
- `ClassBarChartWidget.set_data(class_rows)`: Stores per-class breakdown rows and repaints.
- `ClassBarChartWidget.paintEvent(event)`: Draws horizontal rounded progress bars for each class, colored green (`>= 75%`) or red (`< 75%`).

---

## 4. PyQt6 Windows & Pages (`Interface/`)

### `Interface/GUI.py`
Application entry point and page router.
- `RolePage`: Displays the Student, Professor, and Admin role buttons and emits `role_selected`.
- `LoginPage.setup_ui()`: Builds the login form on the left and the scrollable Demo Login Cheat Sheet on the right.
- `LoginPage.set_role(role)`: Clears inputs, updates the title, and refreshes the cheat sheet for the chosen role.
- `LoginPage.load_cheat_sheet()`: Renders each account with **Copy** and **Fill Login** buttons.
- `LoginPage.copy_creds(username, password)` / `fill_creds(username, password)`: Copies credentials to the clipboard or fills the login fields in one click.
- `LoginPage.attempt_login()`: Validates non-empty inputs, calls `check_credentials()`, and emits `login_succeeded(user)`.
- `MainWindow`: Holds all 5 pages in a `QStackedWidget`; `show_roles()`, `show_login()`, `show_dashboard(user)`, and `closeEvent()` (stops the webcam cleanly when closing).

### `Interface/StudentPage.py`
Read-only student dashboard with charts, expandable QR badge, and absence contesting.
- `setup_ui()`, `make_header()`, `make_top_cards()`, `make_history_card()`: Lays out the donut chart, class bar chart, QR card, and history table.
- `load_student(student_id, student_name)`: Sets the student context and loads attendance + QR badge.
- `load_attendance()`: Updates both charts, displays the `< 75%` warning if needed, fills the history table, and adds a **Contest** button on uncontested `Absent`/`Tardy` rows.
- `open_contest_dialog(record)`: Opens a popup with a reason category dropdown and explanation box, then calls `submit_excusal_request()`.
- `make_qr_badge()`: Generates the student's personal QR code from their authenticated ID and name.
- `open_large_qr()`: Opens a large, bright white-padded QR dialog so a phone camera can scan it cleanly even in dark mode.
- `save_qr()`: Saves the QR badge as a `.png` file via `QFileDialog`.

### `Interface/ProfessorPage.py`
Professor dashboard combining roll call, live QR scanning, and the absence-request inbox.
- `setup_ui()`, `make_header()`, `make_controls()`, `make_main_columns()`: Builds the class/date toolbar and the 3-column layout (roster, webcam, inbox).
- `load_professor(professor_id, professor_name)`: Loads the professor's assigned classes, roster, and pending inbox requests.
- `current_class_and_date()`: Returns `(class_id, yyyy-mm-dd)`.
- `refresh_roster()` / `make_status_dropdown(student_id, current_status)`: Populates the roster table with status dropdowns (`Present`, `Absent`, `Tardy`, `Excused`).
- `on_status_changed(student_id, new_status)`: Calls `save_attendance_status()` to update MySQL and log edits to `Audit_Logs`.
- `refresh_inbox()`: Renders cards for each pending student request with **Approve (Excused)** and **Deny** buttons.
- `handle_excusal(request_id, approve)`: Calls `resolve_excusal_request()` and refreshes both the inbox and roster.
- `start_camera()`, `stop_camera()`, `read_camera_frame()`, `handle_qr_scan()`: Runs OpenCV on a `30ms` `QTimer`, enforces the 3-second cooldown, and calls `record_qr_checkin()`.
- `export_roster()`: Exports the selected class and date roster to `.csv` or `.xlsx`.
- `handle_logout()`: Stops the webcam and returns to the role screen.

### `Interface/RegistrarPage.py`
Master-detail admin dashboard split into three tabs.
- `setup_ui()`, `make_header()`, `make_people_tab()`, `make_classes_tab()`, `make_oversight_tab()`: Builds the three tabs (`Students & Schedules`, `Classes & Rosters`, `Oversight & Audit Logs`).
- `load_dashboard(username)` / `refresh_all()`: Loads people, classes, class summaries, and audit logs.
- `refresh_people()`, `on_person_clicked()`, `refresh_student_schedule()`: Clicking a student immediately loads their enrolled classes on the right.
- `handle_enroll()`, `handle_unenroll(class_id)`: Adds or removes classes from the selected student's schedule.
- `refresh_classes()`, `on_class_clicked()`: Clicking a class immediately displays today's roster on the right.
- `refresh_oversight()`: Populates the `< 75%` flagged class summary table and the read-only `Audit_Logs` table.
- `open_create_class_dialog()`, `open_add_student_dialog()`, `open_add_professor_dialog()`: Modals for adding classes and BCrypt-hashed user accounts.
- `export_master_report()`: Exports class attendance summaries to `.csv` or `.xlsx`.

---

## 5. Automated Tests (`tests/test_attendance.py`)

Runs 10 `unittest` checks against live MySQL covering BCrypt logins, SQL injection blocking, attendance stats and class breakdowns, QR encoding and 3s cooldown, enrollment/duplicate check-in rules, manual status edits writing to `Audit_Logs`, excusal submission and professor approval, Registrar enroll/unenroll, `Audit_Logs` immutability for `attendance_app`, and Pandas CSV/Excel exports.
