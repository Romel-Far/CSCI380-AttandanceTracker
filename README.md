# CSCI 380 Attendance Tracker

Desktop attendance tracker built for Introduction to Software Engineering (CSCI 380) using Python, PyQt6, MySQL, OpenCV, and Pandas. It supports Student, Professor, and Registrar (Admin) accounts.

For a rundown of every file and function in the project, see [docs/CODEBASE_GUIDE.md](docs/CODEBASE_GUIDE.md).

## Roles

- Student: checks overall and per-class attendance charts, gets a warning when attendance drops under 75%, submits excusal requests for Absent or Tardy records, and opens a larger high-contrast QR badge for scanning.
- Professor: picks a class and date to take roll call (`Present`, `Absent`, `Tardy`, `Excused`), scans student QR codes with a webcam (3-second cooldown, blocks duplicate check-ins on the same day), approves or denies student excusal requests in the inbox panel, and exports rosters to `.csv` or `.xlsx`.
- Registrar (Admin): manages students and schedules, creates student/professor accounts and classes, checks class attendance rates (flags classes below 75%), views the read-only `Audit_Logs` table, and exports summary reports.

## Setup

### Requirements

- Python 3.12+ with `pip`
- MySQL Server 8.0+ running on port `3306` (with MySQL Workbench or the `mysql` CLI)
- A webcam (optional, only needed for live QR scanning on the Professor tab)

### Running locally

1. Clone the repo:
   ```powershell
   git clone https://github.com/Romel-Far/CSCI380-AttandanceTracker.git
   cd CSCI380-AttandanceTracker
   ```

2. Set up a virtual environment and install dependencies:
   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
   On macOS or Linux, activate with `source .venv/bin/activate`.

3. Create the MySQL database by opening MySQL Workbench (or `mysql -u root -p`) and running these four scripts in order:
   1. `Database/Attendance Tracker.sql`
   2. `Database/Registrar Migration.sql`
   3. `Database/Security_And_Audit_Migration.sql`
   4. `Database/Excusal_Migration.sql`

4. Copy `.env.example` to `.env`:
   ```powershell
   Copy-Item .env.example .env
   ```
   The defaults in `.env.example` already match the `attendance_app` MySQL user from step 3:
   ```env
   DB_HOST=localhost
   DB_PORT=3306
   DB_USER=attendance_app
   DB_PASSWORD=ChangeMe_App2026!
   DB_NAME=Attandance_Tracker
   ```

5. Hash the seeded demo passwords with BCrypt:
   ```powershell
   python Database/migrate_passwords.py
   ```

6. Run the tests to make sure the database and queries work:
   ```powershell
   python -m unittest discover -s tests -v
   ```

7. Start the app:
   ```powershell
   python Interface/GUI.py
   ```
   The login screen includes a Demo Login Cheat Sheet on the right so you can click Fill Login for any seeded account.

### Common issues

- If you get `Access denied` or `Can't connect to MySQL`, check that the `MySQL80` service is running and that `.env` matches the `attendance_app` user created by `Security_And_Audit_Migration.sql`.
- It is safe to run `Excusal_Migration.sql` or `migrate_passwords.py` more than once; they skip tables that already exist and passwords that are already hashed with `$2b$`.
- Everything except live webcam scanning works fine on a machine without a camera.

## Demo Logins

| Role | Username / Email | Password |
|---|---|---|
| Student | `james.wilson@school.edu` | `StudentDemo123!` |
| Professor | `manderson@school.edu` | `DemoPass123!` |
| Admin (Registrar) | `Amanda Lewis` | `RegistrarDemo123!` |
