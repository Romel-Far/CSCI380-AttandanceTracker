import os
import sys
import tempfile
import unittest

import mysql.connector

# make sure project root and Interface/ are on the path
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
INTERFACE_DIR = os.path.join(ROOT_DIR, "Interface")
for p in (ROOT_DIR, INTERFACE_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from DatabaseConnection import (
    check_credentials,
    export_to_file,
    get_attendance_stats,
    get_audit_logs,
    get_class_roster,
    get_class_summary,
    get_connection,
    get_professor_classes,
    get_student_attendance,
    record_qr_checkin,
    save_attendance_status,
)
from QR.qr_generator import create_student_qr_data, parse_student_qr_data
from QR.qr_scanner import ScanCooldown


class TestAttendanceTracker(unittest.TestCase):
    def test_argon2_login_all_roles(self):
        # valid logins for all 3 roles
        student = check_credentials("james.wilson@school.edu", "StudentDemo123!", "Student")
        self.assertIsNotNone(student)
        self.assertEqual(student["role"], "Student")

        prof = check_credentials("manderson@school.edu", "DemoPass123!", "Professor")
        self.assertIsNotNone(prof)
        self.assertEqual(prof["role"], "Professor")

        admin = check_credentials("Amanda Lewis", "RegistrarDemo123!", "Admin")
        self.assertIsNotNone(admin)
        self.assertEqual(admin["role"], "Admin")

        # wrong password should fail
        self.assertIsNone(check_credentials("manderson@school.edu", "WrongPass!", "Professor"))

    def test_sql_injection_blocked(self):
        # classic SQL injection payload should not log in
        bad = check_credentials("' OR '1'='1", "anything", "Professor")
        self.assertIsNone(bad)

    def test_student_stats_and_low_flag(self):
        low = get_attendance_stats([{"status": "Present"}, {"status": "Absent"}, {"status": "Absent"}])
        self.assertEqual(low["rate_pct"], 33.3)
        self.assertTrue(low["low_flag"])

        ok = get_attendance_stats([{"status": "Present"}, {"status": "Excused"}])
        self.assertEqual(ok["rate_pct"], 100.0)
        self.assertFalse(ok["low_flag"])

    def test_qr_payload_and_cooldown(self):
        text = create_student_qr_data(1, "James Wilson")
        parsed = parse_student_qr_data(text)
        self.assertEqual(parsed, {"student_id": 1, "student_name": "James Wilson"})

        cooldown = ScanCooldown(cooldown_seconds=3)
        self.assertTrue(cooldown.can_scan(1))
        self.assertFalse(cooldown.can_scan(1))

    def test_qr_checkin_rules(self):
        # student 1 is not enrolled in class 7 -> rejected
        ok, msg = record_qr_checkin(1, 7)
        self.assertFalse(ok)
        self.assertIn("not in this class", msg)

        # student 1 already has today's sample attendance in class 1 -> duplicate rejected
        ok_dup, msg_dup = record_qr_checkin(1, 1)
        self.assertFalse(ok_dup)
        self.assertIn("already checked in", msg_dup)

    def test_manual_correction_writes_audit_log(self):
        # toggle student 1 in class 1 to Tardy and back to Present, then check Audit_Logs
        ok1, _ = save_attendance_status(1, 1, "Tardy", actor_id=1, actor_role="Professor")
        self.assertTrue(ok1)
        ok2, _ = save_attendance_status(1, 1, "Present", actor_id=1, actor_role="Professor")
        self.assertTrue(ok2)

        logs = get_audit_logs(limit=5)
        self.assertTrue(len(logs) >= 2)
        self.assertEqual(logs[0]["new_status"], "Present")
        self.assertEqual(logs[0]["old_status"], "Tardy")

    def test_audit_log_is_immutable_for_app_user(self):
        # attendance_app should NOT be allowed to delete or update Audit_Logs
        conn = get_connection()
        cur = conn.cursor()
        with self.assertRaises(mysql.connector.Error):
            cur.execute("DELETE FROM Audit_Logs WHERE audit_id = 1")
        cur.close()

    def test_queries_and_pandas_export(self):
        self.assertTrue(len(get_student_attendance(1)) > 0)
        self.assertTrue(len(get_professor_classes(1)) > 0)
        roster = get_class_roster(1)
        self.assertTrue(len(roster) > 0)
        self.assertTrue(len(get_class_summary()) > 0)

        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = os.path.join(tmpdir, "test.csv")
            xlsx_path = os.path.join(tmpdir, "test.xlsx")
            export_to_file(roster, csv_path)
            export_to_file(roster, xlsx_path)
            self.assertTrue(os.path.exists(csv_path))
            self.assertTrue(os.path.exists(xlsx_path))


if __name__ == "__main__":
    unittest.main()
