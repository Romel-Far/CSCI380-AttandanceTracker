# CSCI 380 Attendance Tracker

Class project for Introduction to Software Engineering (CSCI 380). It's a desktop attendance tracker built with Python, PyQt6, MySQL, OpenCV, and Pandas for Students, Professors, and the Registrar.

## What Each Role Can Do
- Student: view overall and per-class attendance charts, see a warning if attendance drops below 75%, contest Absent or Tardy records, and open an enlarged high-contrast QR badge for phone scanning.
- Professor: pick a class and date, take roll call (`Present`, `Absent`, `Tardy`, `Excused`), scan student QR codes with the webcam (3-second cooldown + blocks duplicate daily check-ins), review student absence requests in the inbox side panel, and export attendance to `.csv` or `.xlsx`.
- Registrar (Admin): manage students and class schedules in master-detail tabs, add new student or professor accounts, create classes, inspect class attendance rates (flags anything under 75%), view the read-only `Audit_Logs` table, and export master reports.

## Security & Database Notes
Passwords are hashed with BCrypt (`bcrypt`), and all SQL queries use `%s` parameterization to block SQL injection. Database login details live in `.env` (not committed to git), and the app connects through a restricted `attendance_app` MySQL user that cannot edit or delete `Audit_Logs`.

## Setup
1. Install Python packages:
   ```powershell
   pip install -r requirements.txt
   ```
2. Run the SQL scripts in order on your local MySQL server:
   - `Database/Attendance Tracker.sql`
   - `Database/Registrar Migration.sql`
   - `Database/Security_And_Audit_Migration.sql`
   - `Database/Excusal_Migration.sql`
3. Copy `.env.example` to `.env` and fill in your MySQL settings.
4. Hash the demo passwords in the database:
   ```powershell
   python Database/migrate_passwords.py
   ```
5. Start the app (launches maximized with a built-in Demo Login Cheat Sheet on the login screen):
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
| Student | `james.wilson@school.edu` | `StudentDemo123!` |
| Professor | `manderson@school.edu` | `DemoPass123!` |
| Admin (Registrar) | `Amanda Lewis` | `RegistrarDemo123!` |
