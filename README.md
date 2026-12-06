# CSCI 380 Attendance Tracker

Class project for Introduction to Software Engineering (CSCI 380). A desktop attendance tracker built with Python, PyQt6, MySQL, OpenCV, and Pandas for Students, Professors, and the Registrar.

## What Each Role Can Do
- **Student**: See your own attendance history, overall attendance %, a warning if you drop below 75%, and your personal QR badge (view or save as PNG).
- **Professor**: Pick your class and date, take roll call (`Present`, `Absent`, `Tardy`, `Excused`), scan student QR codes with the webcam (3-second cooldown + blocks duplicate daily check-ins), and export attendance to `.csv` or `.xlsx`.
- **Registrar (Admin)**: Search students and professors, check class attendance rates (flags classes under 75%), manage schedules/classes, view the read-only `Audit_Logs` table, and export master reports.

## Security & Database Notes
- Passwords are hashed with **Argon2id** (`argon2-cffi`).
- All SQL queries use `%s` parameterization to block SQL injection.
- Database login details live in `.env` (not committed to git), and the app uses a restricted `attendance_app` MySQL user that cannot edit or delete `Audit_Logs`.

## Setup
1. Install Python packages:
   ```powershell
   pip install -r requirements.txt
   ```
2. Run the SQL scripts in order on your local MySQL server:
   - `Database/Attendance Tracker.sql`
   - `Database/Registrar Migration.sql`
   - `Database/Security_And_Audit_Migration.sql`
3. Copy `.env.example` to `.env` and fill in your MySQL settings.
4. Hash the demo passwords in the database:
   ```powershell
   python Database/migrate_passwords.py
   ```
5. Start the app:
   ```powershell
   python Interface/GUI.py
   ```
6. Run the tests:
   ```powershell
   python -m unittest discover -s tests -v
   ```

## Demo Logins
| Role | Username / Email | Password |
|---|---|---|
| **Student** | `james.wilson@school.edu` | `StudentDemo123!` |
| **Professor** | `manderson@school.edu` | `DemoPass123!` |
| **Admin (Registrar)** | `Amanda Lewis` | `RegistrarDemo123!` |
