-- Run after Attendance Tracker.sql and Registrar Migration.sql.
-- Adds student passwords, attendance statuses, daily unique check-in constraint,
-- Audit_Logs, and the restricted attendance_app user.

USE Attandance_Tracker;

-- Student password column (hashed with bcrypt by migrate_passwords.py)
ALTER TABLE Students
    ADD COLUMN student_password VARCHAR(255) NULL;

-- Add status column and prevent duplicate daily check-ins
ALTER TABLE Attandance
    ADD COLUMN status ENUM('Present', 'Absent', 'Tardy', 'Excused') NOT NULL DEFAULT 'Present',
    ADD COLUMN updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP;

-- Fill status from the old boolean columns
UPDATE Attandance
SET status = CASE
    WHEN professor_confirmation = TRUE OR student_confirmation = TRUE THEN 'Present'
    ELSE 'Absent'
END;

ALTER TABLE Attandance
    ADD CONSTRAINT uq_attendance_daily UNIQUE (student_id, class_id, attendance_date);

-- Track manual attendance status edits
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

-- App DB user with no UPDATE/DELETE on Audit_Logs
CREATE USER IF NOT EXISTS 'attendance_app'@'localhost' IDENTIFIED BY 'ChangeMe_App2026!';
REVOKE ALL PRIVILEGES, GRANT OPTION FROM 'attendance_app'@'localhost';

GRANT SELECT, INSERT, UPDATE ON Attandance_Tracker.Students TO 'attendance_app'@'localhost';
GRANT SELECT, INSERT, UPDATE ON Attandance_Tracker.Professors TO 'attendance_app'@'localhost';
GRANT SELECT, INSERT, UPDATE ON Attandance_Tracker.Registrar TO 'attendance_app'@'localhost';
GRANT SELECT, INSERT, UPDATE ON Attandance_Tracker.Classes TO 'attendance_app'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON Attandance_Tracker.StudentClasses TO 'attendance_app'@'localhost';
GRANT SELECT, INSERT, UPDATE ON Attandance_Tracker.Attandance TO 'attendance_app'@'localhost';
-- Read and insert only on Audit_Logs
GRANT SELECT, INSERT ON Attandance_Tracker.Audit_Logs TO 'attendance_app'@'localhost';

FLUSH PRIVILEGES;
