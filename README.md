# CSCI 380 Attendance Tracker

Class project for Introduction to Software Engineering (CSCI 380). It's a desktop attendance tracker built with Python, PyQt6, MySQL, OpenCV, and Pandas for Students, Professors, and the Registrar.

## Project Documentation
- For a full script-by-script and function-by-function breakdown, see [docs/CODEBASE_GUIDE.md](docs/CODEBASE_GUIDE.md).
- For the original feature roadmap, see [docs/MoSCoW-Implementation-Plan.md](docs/MoSCoW-Implementation-Plan.md).

## What Each Role Can Do
- Student: view overall and per-class attendance charts, see a warning if attendance drops below 75%, contest Absent or Tardy records, and open an enlarged high-contrast QR badge for phone scanning.
- Professor: pick a class and date, take roll call (`Present`, `Absent`, `Tardy`, `Excused`), scan student QR codes with the webcam (3-second cooldown + blocks duplicate daily check-ins), review student absence requests in the inbox side panel, and export attendance to `.csv` or `.xlsx`.
- Registrar (Admin): manage students and class schedules in master-detail tabs, add new student or professor accounts, create classes, inspect class attendance rates (flags anything under 75%), view the read-only `Audit_Logs` table, and export master reports.

## Setting Up on Another Device

### Prerequisites
- Python 3.12+ (with `pip`)
- MySQL Server 8.0+ (running locally on port `3306`) and MySQL Workbench or the `mysql` CLI
- A webcam (optional, only needed for live QR scanning on the Professor screen)

### Step-by-Step Setup
1. **Clone the repository:**
   ```powershell
   git clone https://github.com/Romel-Far/CSCI380-AttandanceTracker.git
   cd CSCI380-AttandanceTracker
   ```
2. **Create a virtual environment (recommended) and install dependencies:**
   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
   *(On macOS/Linux, activate with `source .venv/bin/activate`.)*
3. **Set up the MySQL database:**
   Open MySQL Workbench (or `mysql -u root -p`) and run these four SQL files **in exact order**:
   1. `Database/Attendance Tracker.sql`
   2. `Database/Registrar Migration.sql`
   3. `Database/Security_And_Audit_Migration.sql`
   4. `Database/Excusal_Migration.sql`
4. **Create your `.env` file:**
   Copy `.env.example` to `.env`:
   ```powershell
   Copy-Item .env.example .env
   ```
   The default values in `.env.example` already match the `attendance_app` MySQL user created in step 3:
   ```env
   DB_HOST=localhost
   DB_PORT=3306
   DB_USER=attendance_app
   DB_PASSWORD=ChangeMe_App2026!
   DB_NAME=Attandance_Tracker
   ```
5. **Hash the demo passwords with BCrypt:**
   ```powershell
   python Database/migrate_passwords.py
   ```
6. **Verify everything works with the test suite:**
   ```powershell
   python -m unittest discover -s tests -v
   ```
7. **Launch the app:**
   ```powershell
   python Interface/GUI.py
   ```
   The app opens maximized with a built-in **Demo Login Cheat Sheet** on the login screen so you can click **Fill Login** for any account.

### Quick Troubleshooting
- **`Access denied` or `Can't connect to MySQL`:** Make sure the `MySQL80` service is running and your `.env` matches the `attendance_app` user created by `Security_And_Audit_Migration.sql`.
- **Forgot which SQL scripts ran:** Running `Excusal_Migration.sql` or `migrate_passwords.py` twice is safe, as they skip already-created tables and already-hashed `$2b$` passwords.
- **No webcam on the test device:** Student, Registrar, manual Professor roll call, inbox approvals, and CSV/Excel exports all work without a webcam.

## Demo Logins
| Role | Username / Email | Password |
|---|---|---|
| Student | `james.wilson@school.edu` | `StudentDemo123!` |
| Professor | `manderson@school.edu` | `DemoPass123!` |
| Admin (Registrar) | `Amanda Lewis` | `RegistrarDemo123!` |
