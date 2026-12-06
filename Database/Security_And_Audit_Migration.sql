-- Run this after Attendance Tracker.sql and Registrar Migration.sql
-- Adds student passwords, attendance statuses, daily duplicate protection,
-- the Audit_Logs table, and the attendance_app MySQL user.

USE Attandance_Tracker;

-- 1. Add password column for student logins (hashed with argon2 by migrate_passwords.py)
ALTER TABLE Students
    ADD COLUMN student_password VARCHAR(255) NULL;

-- 2. Add status column and block duplicate check-ins on the same day
ALTER TABLE Attandance
    ADD COLUMN status ENUM('Present', 'Absent', 'Tardy', 'Excused') NOT NULL DEFAULT 'Present',
    ADD COLUMN updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP;

-- Backfill status from legacy boolean columns if present
UPDATE Attandance
SET status = CASE
    WHEN professor_confirmation = TRUE OR student_confirmation = TRUE THEN 'Present'
    ELSE 'Absent'
END;

ALTER TABLE Attandance
    ADD CONSTRAINT uq_attendance_daily UNIQUE (student_id, class_id, attendance_date);

-- 3. Audit_Logs table to track manual attendance edits
CREATE TABLE IF NOT EXISTS Audit_Logs (
    audit_id INT AUTO_INCREMENT PRIMARY KEY,
    log_id INT NOT NULL,
    student_id INT NOT NULL,
    actor_user_id INT NOT NULL,
    actor_role ENUM('Professor', 'Registrar') NOT NULL,
    old_status VARCHAR(20) NOT NULL,
    new_status VARCHAR(20) NOT NULL,
    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_audit_attendance FOREIGN KEY (log_id)
        REFERENCES Attandance(Attendance_id) ON DELETE CASCADE,
    CONSTRAINT fk_audit_student FOREIGN KEY (student_id)
        REFERENCES Students(student_id) ON DELETE CASCADE
);

-- 4. App user with limited permissions (no UPDATE/DELETE on Audit_Logs)
CREATE USER IF NOT EXISTS 'attendance_app'@'localhost' IDENTIFIED BY 'ChangeMe_App2026!';
REVOKE ALL PRIVILEGES, GRANT OPTION FROM 'attendance_app'@'localhost';

GRANT SELECT, INSERT, UPDATE ON Attandance_Tracker.Students TO 'attendance_app'@'localhost';
GRANT SELECT, INSERT, UPDATE ON Attandance_Tracker.Professors TO 'attendance_app'@'localhost';
GRANT SELECT, INSERT, UPDATE ON Attandance_Tracker.Registrar TO 'attendance_app'@'localhost';
GRANT SELECT, INSERT, UPDATE ON Attandance_Tracker.Classes TO 'attendance_app'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON Attandance_Tracker.StudentClasses TO 'attendance_app'@'localhost';
GRANT SELECT, INSERT, UPDATE ON Attandance_Tracker.Attandance TO 'attendance_app'@'localhost';
-- Append-only permissions on Audit_Logs: no UPDATE or DELETE allowed
GRANT SELECT, INSERT ON Attandance_Tracker.Audit_Logs TO 'attendance_app'@'localhost';

FLUSH PRIVILEGES;
