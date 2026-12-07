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
    get_all_demo_accounts,
    get_attendance_stats,
    get_audit_logs,
    get_class_roster,
    get_class_summary,
    get_connection,
    get_professor_classes,
    get_professor_excusal_inbox,
    get_student_attendance,
    get_student_class_breakdown,
    record_qr_checkin,
    resolve_excusal_request,
    save_attendance_status,
    submit_excusal_request,
)
from QR.qr_generator import create_student_qr_data, parse_student_qr_data
from QR.qr_scanner import ScanCooldown
from RegistrarData import enroll_student, get_all_classes, get_student_enrollments, search_people, unenroll_student


class TestAttendanceTracker(unittest.TestCase):
    def test_bcrypt_login_all_roles(self):
        student = check_credentials("james.wilson@school.edu", "StudentDemo123!", "Student")
        self.assertIsNotNone(student)
        self.assertEqual(student["role"], "Student")

        prof = check_credentials("manderson@school.edu", "DemoPass123!", "Professor")
        self.assertIsNotNone(prof)
        self.assertEqual(prof["role"], "Professor")

        admin = check_credentials("Amanda Lewis", "RegistrarDemo123!", "Admin")
        self.assertIsNotNone(admin)
        self.assertEqual(admin["role"], "Admin")

        self.assertIsNone(check_credentials("manderson@school.edu", "WrongPass!", "Professor"))
        self.assertTrue(len(get_all_demo_accounts()) >= 21)

    def test_sql_injection_blocked(self):
        self.assertIsNone(check_credentials("' OR '1'='1", "anything", "Professor"))

    def test_student_stats_and_breakdown(self):
        records = [
            {"class_name": "Math", "status": "Present"},
            {"class_name": "Math", "status": "Absent"},
            {"class_name": "Art", "status": "Absent"},
        ]
        stats = get_attendance_stats(records)
        self.assertEqual(stats["rate_pct"], 33.3)
        self.assertTrue(stats["low_flag"])
        breakdown = get_student_class_breakdown(records)
        self.assertEqual(len(breakdown), 2)

    def test_qr_payload_and_cooldown(self):
        text = create_student_qr_data(1, "James Wilson")
        self.assertEqual(parse_student_qr_data(text), {"student_id": 1, "student_name": "James Wilson"})
        cooldown = ScanCooldown(cooldown_seconds=3)
        self.assertTrue(cooldown.can_scan(1))
        self.assertFalse(cooldown.can_scan(1))

    def test_qr_checkin_rules(self):
        ok, msg = record_qr_checkin(1, 7)
        self.assertFalse(ok)
        self.assertIn("not in this class", msg)

        ok_dup, msg_dup = record_qr_checkin(1, 1)
        self.assertFalse(ok_dup)
        self.assertIn("already checked in", msg_dup)

    def test_manual_correction_writes_audit_log(self):
        ok1, _ = save_attendance_status(1, 1, "Tardy", actor_id=1, actor_role="Professor")
        self.assertTrue(ok1)
        ok2, _ = save_attendance_status(1, 1, "Present", actor_id=1, actor_role="Professor")
        self.assertTrue(ok2)

        logs = get_audit_logs(limit=5)
        self.assertTrue(len(logs) >= 2)
        self.assertEqual(logs[0]["new_status"], "Present")

    def test_excusal_request_and_inbox_approval(self):
        # find student 2's Absent record in class 3 (Biology, professor_id=3)
        rows = get_student_attendance(2)
        target = next((r for r in rows if r["class_id"] == 3), None)
        self.assertIsNotNone(target)

        if target["excusal_status"] == "None":
            ok, _ = submit_excusal_request(target["log_id"], 2, 3, "Medical", "Doctor appointment")
            self.assertTrue(ok)
            # duplicate request for the same record should be blocked
            ok_dup, _ = submit_excusal_request(target["log_id"], 2, 3, "Other", "Duplicate")
            self.assertFalse(ok_dup)

            inbox = get_professor_excusal_inbox(3)
            req = next((i for i in inbox if i["log_id"] == target["log_id"]), None)
            self.assertIsNotNone(req)
            ok_app, _ = resolve_excusal_request(req["request_id"], professor_id=3, approve=True)
            self.assertTrue(ok_app)

    def test_registrar_enroll_and_unenroll(self):
        self.assertTrue(len(search_people("Students", "James")) >= 1)
        self.assertTrue(len(get_all_classes()) >= 7)
        # enroll student 1 in class 7 temporarily, then remove
        ok_add, _ = enroll_student(1, 7)
        self.assertTrue(ok_add)
        enrolled_ids = [c["class_id"] for c in get_student_enrollments(1)]
        self.assertIn(7, enrolled_ids)
        ok_rem, _ = unenroll_student(1, 7)
        self.assertTrue(ok_rem)

    def test_audit_log_is_immutable_for_app_user(self):
        conn = get_connection()
        cur = conn.cursor()
        with self.assertRaises(mysql.connector.Error):
            cur.execute("DELETE FROM Audit_Logs WHERE audit_id = 1")
        cur.close()

    def test_queries_and_pandas_export(self):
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
