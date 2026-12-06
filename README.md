# CSCI380-AttandanceTracker

Multi-role desktop Attendance Tracker built with **Python**, **PyQt6**, **MySQL**, **Argon2id**, **OpenCV**, and **Pandas**.

## Features
- **Role-Based Access Control (RBAC)**:
  - **Student**: Read-only attendance history, overall percentage, `< 75%` low-attendance warning, and personal QR badge generator/exporter.
  - **Professor**: Assigned class & date selector, rapid manual roll call (`Present`, `Absent`, `Tardy`, `Excused`), embedded non-blocking OpenCV QR scanner (`QTimer` 30ms, 3s cooldown, daily duplicate prevention), and CSV/Excel export.
  - **Registrar (Admin)**: People search, class attendance oversight (`< 75%` flags), schedule/class management, read-only immutable `Audit_Logs` viewer, and master CSV/Excel export.
- **Security**: Argon2id password hashing, parameterized SQL queries (`%s`), `.env` credential loading, least-privilege MySQL app account, and append-only `Audit_Logs`.

## Setup
1. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```
2. **Initialize MySQL database** (run in order as MySQL admin):
   - `Database/Attendance Tracker.sql`
   - `Database/Registrar Migration.sql`
   - `Database/Security_And_Audit_Migration.sql`
3. **Configure `.env`:**
   Copy `.env.example` to `.env` and set your MySQL credentials.
4. **Hash demo passwords with Argon2id:**
   ```powershell
   python Database/migrate_passwords.py
   ```
5. **Run the application:**
   ```powershell
   python Interface/GUI.py
   ```

## Demo Logins
| Role | Username / Email | Password |
|---|---|---|
| **Student** | `james.wilson@school.edu` | `StudentDemo123!` |
| **Professor** | `manderson@school.edu` | `DemoPass123!` |
| **Admin (Registrar)** | `Amanda Lewis` | `RegistrarDemo123!` |
