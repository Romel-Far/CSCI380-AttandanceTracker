import os
from datetime import date

import bcrypt
import mysql.connector
import pandas as pd
from dotenv import load_dotenv

# load database settings from .env
load_dotenv()
connection = None

ATTENDANCE_STATUSES = ("Present", "Absent", "Tardy", "Excused")
LOW_ATTENDANCE_LIMIT = 75.0
DEMO_PASSWORDS = {
    "Student": "StudentDemo123!",
    "Professor": "DemoPass123!",
    "Admin": "RegistrarDemo123!",
}


def get_connection():
    global connection
    if connection is not None:
        try:
            connection.ping(reconnect=True, attempts=1, delay=0)
            if connection.is_connected():
                return connection
        except mysql.connector.Error:
            connection = None
    try:
        connection = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "3306")),
            user=os.getenv("DB_USER", "attendance_app"),
            password=os.getenv("DB_PASSWORD", ""),
            database=os.getenv("DB_NAME", "Attandance_Tracker"),
        )
    except mysql.connector.Error as err:
        print("Database connection error:", err)
        connection = None
    return connection


def hash_password(plain_password):
    return bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(stored_hash, plain_password):
    if not stored_hash or not stored_hash.startswith("$2"):
        return False
    return bcrypt.checkpw(plain_password.encode("utf-8"), stored_hash.encode("utf-8"))


def check_credentials(username, password, role):
    queries = {
        "Student": (
            "SELECT student_id, student_name, student_password FROM Students "
            "WHERE student_email = %s OR CAST(student_id AS CHAR) = %s LIMIT 1",
            (username, username),
        ),
        "Professor": (
            "SELECT professor_id, professor_name, professor_password FROM Professors "
            "WHERE professor_email = %s OR professor_name = %s LIMIT 1",
            (username, username),
        ),
        "Admin": (
            "SELECT registrar_id, registrar_name, registrar_password FROM Registrar "
            "WHERE registrar_name = %s LIMIT 1",
            (username,),
        ),
    }
    query_info = queries.get(role)
    conn = get_connection()
    if not query_info or not conn or not conn.is_connected():
        return None
    cur = conn.cursor()
    try:
        cur.execute(query_info[0], query_info[1])
        row = cur.fetchone()
        if not row or not verify_password(row[2], password):
            return None
        return {"user_id": int(row[0]), "name": str(row[1]), "role": role}
    finally:
        cur.close()


def get_all_demo_accounts():
    # pulls all accounts from the DB so the login cheat sheet stays in sync
    conn = get_connection()
    if not conn or not conn.is_connected():
        return []
    cur = conn.cursor()
    accounts = []
    try:
        cur.execute("SELECT student_name, student_email FROM Students ORDER BY student_id")
        for name, email in cur.fetchall():
            accounts.append({"role": "Student", "name": name, "login": email, "password": DEMO_PASSWORDS["Student"]})
        cur.execute("SELECT professor_name, professor_email FROM Professors ORDER BY professor_id")
        for name, email in cur.fetchall():
            accounts.append({"role": "Professor", "name": name, "login": email, "password": DEMO_PASSWORDS["Professor"]})
        cur.execute("SELECT registrar_name FROM Registrar ORDER BY registrar_id")
        for (name,) in cur.fetchall():
            accounts.append({"role": "Admin", "name": name, "login": name, "password": DEMO_PASSWORDS["Admin"]})
        return accounts
    finally:
        cur.close()


def get_student_attendance(student_id):
    conn = get_connection()
    if not conn or not conn.is_connected():
        return []
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            """SELECT a.Attendance_id AS log_id, a.class_id, c.class_name,
                      a.attendance_date, a.status,
                      COALESCE(er.request_status, 'None') AS excusal_status
               FROM Attandance a
               JOIN Classes c ON c.class_id = a.class_id
               LEFT JOIN Excusal_Requests er ON er.log_id = a.Attendance_id
               WHERE a.student_id = %s
               ORDER BY a.attendance_date DESC, c.class_name""",
            (student_id,),
        )
        return cur.fetchall()
    finally:
        cur.close()


def get_attendance_stats(records):
    total = len(records)
    present = sum(1 for r in records if r["status"] in ("Present", "Excused"))
    tardy = sum(1 for r in records if r["status"] == "Tardy")
    absent = sum(1 for r in records if r["status"] == "Absent")
    rate = round(((present + 0.5 * tardy) / total) * 100.0, 1) if total > 0 else 100.0
    return {
        "total": total,
        "present": present,
        "tardy": tardy,
        "absent": absent,
        "rate_pct": rate,
        "low_flag": total > 0 and rate < LOW_ATTENDANCE_LIMIT,
    }


def get_student_class_breakdown(records):
    # group records by class_name for the student bar chart
    grouped = {}
    for row in records:
        grouped.setdefault(row["class_name"], []).append(row)
    result = []
    for class_name, items in sorted(grouped.items()):
        stats = get_attendance_stats(items)
        result.append({"label": class_name, "rate_pct": stats["rate_pct"], "total": stats["total"]})
    return result


def submit_excusal_request(log_id, student_id, class_id, reason_category, explanation):
    clean_text = explanation.strip()
    if not clean_text:
        return False, "Please enter an explanation."
    conn = get_connection()
    if not conn or not conn.is_connected():
        return False, "Database not connected."
    cur = conn.cursor()
    try:
        cur.execute("SELECT 1 FROM Excusal_Requests WHERE log_id = %s LIMIT 1", (log_id,))
        if cur.fetchone() is not None:
            return False, "You already submitted a request for this record."
        cur.execute(
            """INSERT INTO Excusal_Requests (log_id, student_id, class_id, reason_category, explanation)
               VALUES (%s, %s, %s, %s, %s)""",
            (log_id, student_id, class_id, reason_category, clean_text),
        )
        conn.commit()
        return True, "Excusal request sent to your professor."
    except mysql.connector.Error as err:
        return False, f"DB error: {err}"
    finally:
        cur.close()


def get_professor_classes(professor_id):
    conn = get_connection()
    if not conn or not conn.is_connected():
        return []
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            "SELECT class_id, class_name, class_level FROM Classes WHERE professor_id = %s ORDER BY class_name",
            (professor_id,),
        )
        return cur.fetchall()
    finally:
        cur.close()


def get_class_roster(class_id, target_date=None):
    day = target_date or date.today().isoformat()
    conn = get_connection()
    if not conn or not conn.is_connected():
        return []
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            """SELECT s.student_id, s.student_name, a.Attendance_id AS log_id,
                      COALESCE(a.status, 'Unmarked') AS status
               FROM StudentClasses sc
               JOIN Students s ON s.student_id = sc.student_id
               LEFT JOIN Attandance a
                 ON a.student_id = sc.student_id AND a.class_id = sc.class_id AND a.attendance_date = %s
               WHERE sc.class_id = %s
               ORDER BY s.student_name""",
            (day, class_id),
        )
        return cur.fetchall()
    finally:
        cur.close()


def get_professor_excusal_inbox(professor_id):
    conn = get_connection()
    if not conn or not conn.is_connected():
        return []
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            """SELECT er.request_id, er.log_id, er.student_id, s.student_name,
                      c.class_id, c.class_name, a.attendance_date, a.status AS current_status,
                      er.reason_category, er.explanation, er.created_at
               FROM Excusal_Requests er
               JOIN Classes c ON c.class_id = er.class_id
               JOIN Students s ON s.student_id = er.student_id
               JOIN Attandance a ON a.Attendance_id = er.log_id
               WHERE c.professor_id = %s AND er.request_status = 'Pending'
               ORDER BY er.created_at ASC""",
            (professor_id,),
        )
        return cur.fetchall()
    finally:
        cur.close()


def resolve_excusal_request(request_id, professor_id, approve):
    conn = get_connection()
    if not conn or not conn.is_connected():
        return False, "Database not connected."
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT er.log_id, er.student_id, a.status FROM Excusal_Requests er "
            "JOIN Attandance a ON a.Attendance_id = er.log_id "
            "WHERE er.request_id = %s AND er.request_status = 'Pending' LIMIT 1",
            (request_id,),
        )
        row = cur.fetchone()
        if not row:
            return False, "Request already handled."
        log_id, student_id, old_status = int(row[0]), int(row[1]), str(row[2])
        new_req_status = "Approved" if approve else "Denied"
        cur.execute(
            "UPDATE Excusal_Requests SET request_status = %s, reviewed_at = NOW(), reviewed_by = %s WHERE request_id = %s",
            (new_req_status, professor_id, request_id),
        )
        if approve and old_status != "Excused":
            cur.execute("UPDATE Attandance SET status = 'Excused', professor_confirmation = TRUE WHERE Attendance_id = %s", (log_id,))
            cur.execute(
                "INSERT INTO Audit_Logs (log_id, student_id, actor_user_id, actor_role, old_status, new_status) "
                "VALUES (%s, %s, %s, 'Professor', %s, 'Excused')",
                (log_id, student_id, professor_id, old_status),
            )
        conn.commit()
        return True, f"Request {new_req_status.lower()}."
    except mysql.connector.Error as err:
        conn.rollback()
        return False, f"DB error: {err}"
    finally:
        cur.close()


def record_qr_checkin(student_id, class_id, target_date=None):
    day = target_date or date.today().isoformat()
    conn = get_connection()
    if not conn or not conn.is_connected():
        return False, "Database not connected."
    cur = conn.cursor()
    try:
        cur.execute("SELECT 1 FROM StudentClasses WHERE student_id = %s AND class_id = %s LIMIT 1", (student_id, class_id))
        if cur.fetchone() is None:
            return False, f"Student #{student_id} is not in this class."
        cur.execute("SELECT Attendance_id FROM Attandance WHERE student_id = %s AND class_id = %s AND attendance_date = %s", (student_id, class_id, day))
        if cur.fetchone() is not None:
            return False, f"Student #{student_id} already checked in on {day}."
        cur.execute(
            "INSERT INTO Attandance (student_id, class_id, attendance_date, student_confirmation, professor_confirmation, status) "
            "VALUES (%s, %s, %s, TRUE, TRUE, 'Present')",
            (student_id, class_id, day),
        )
        conn.commit()
        return True, f"Checked in for {day}."
    except mysql.connector.Error as err:
        return False, f"DB error: {err}"
    finally:
        cur.close()


def save_attendance_status(student_id, class_id, new_status, actor_id, actor_role, target_date=None):
    if new_status not in ATTENDANCE_STATUSES:
        return False, f"Invalid status: {new_status}"
    day = target_date or date.today().isoformat()
    conn = get_connection()
    if not conn or not conn.is_connected():
        return False, "Database not connected."
    cur = conn.cursor()
    try:
        cur.execute("SELECT Attendance_id, status FROM Attandance WHERE student_id = %s AND class_id = %s AND attendance_date = %s LIMIT 1", (student_id, class_id, day))
        existing = cur.fetchone()
        if existing is None:
            cur.execute(
                "INSERT INTO Attandance (student_id, class_id, attendance_date, student_confirmation, professor_confirmation, status) "
                "VALUES (%s, %s, %s, %s, TRUE, %s)",
                (student_id, class_id, day, new_status == "Present", new_status),
            )
            conn.commit()
            return True, f"Marked {new_status}."
        log_id, old_status = int(existing[0]), str(existing[1])
        if old_status == new_status:
            return True, f"Already {new_status}."
        cur.execute("UPDATE Attandance SET status = %s, professor_confirmation = TRUE WHERE Attendance_id = %s", (new_status, log_id))
        audit_role = "Registrar" if actor_role == "Admin" else "Professor"
        cur.execute(
            "INSERT INTO Audit_Logs (log_id, student_id, actor_user_id, actor_role, old_status, new_status) VALUES (%s, %s, %s, %s, %s, %s)",
            (log_id, student_id, actor_id, audit_role, old_status, new_status),
        )
        conn.commit()
        return True, f"Changed {old_status} -> {new_status} (logged)."
    except mysql.connector.Error as err:
        conn.rollback()
        return False, f"DB error: {err}"
    finally:
        cur.close()


def get_class_summary():
    conn = get_connection()
    if not conn or not conn.is_connected():
        return []
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            """SELECT c.class_id, c.class_name, c.class_level, c.size,
                      COALESCE(p.professor_name, 'Unassigned') AS professor_name,
                      COUNT(a.Attendance_id) AS total_records,
                      SUM(CASE WHEN a.status IN ('Present', 'Excused') THEN 1 ELSE 0 END) AS present_records
               FROM Classes c
               LEFT JOIN Professors p ON p.professor_id = c.professor_id
               LEFT JOIN Attandance a ON a.class_id = c.class_id
               GROUP BY c.class_id, c.class_name, c.class_level, c.size, p.professor_name
               ORDER BY c.class_name"""
        )
        rows = cur.fetchall()
        for row in rows:
            total, present = int(row["total_records"] or 0), int(row["present_records"] or 0)
            row["rate_pct"] = round((present / total) * 100.0, 1) if total > 0 else 100.0
            row["low_flag"] = total > 0 and row["rate_pct"] < LOW_ATTENDANCE_LIMIT
        return rows
    finally:
        cur.close()


def get_audit_logs(limit=200):
    conn = get_connection()
    if not conn or not conn.is_connected():
        return []
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("SELECT audit_id, log_id, student_id, actor_user_id, actor_role, old_status, new_status, changed_at FROM Audit_Logs ORDER BY changed_at DESC, audit_id DESC LIMIT %s", (limit,))
        return cur.fetchall()
    finally:
        cur.close()


def export_to_file(rows, file_path):
    if not rows:
        raise ValueError("No records to export.")
    df = pd.DataFrame(rows)
    if file_path.lower().endswith(".xlsx"):
        df.to_excel(file_path, index=False, engine="openpyxl")
    else:
        df.to_csv(file_path, index=False)
