-- Adds Excusal_Requests so students can contest Absent/Tardy records
-- and professors can approve or deny them from their inbox.

USE Attandance_Tracker;

CREATE TABLE IF NOT EXISTS Excusal_Requests (
    request_id INT AUTO_INCREMENT PRIMARY KEY,
    log_id INT NOT NULL,
    student_id INT NOT NULL,
    class_id INT NOT NULL,
    reason_category VARCHAR(50) NOT NULL,
    explanation TEXT NOT NULL,
    request_status ENUM('Pending', 'Approved', 'Denied') NOT NULL DEFAULT 'Pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    reviewed_at TIMESTAMP NULL,
    reviewed_by INT NULL,
    UNIQUE KEY uq_excusal_log (log_id),
    CONSTRAINT fk_excusal_log FOREIGN KEY (log_id)
        REFERENCES Attandance(Attendance_id) ON DELETE CASCADE,
    CONSTRAINT fk_excusal_student FOREIGN KEY (student_id)
        REFERENCES Students(student_id) ON DELETE CASCADE,
    CONSTRAINT fk_excusal_class FOREIGN KEY (class_id)
        REFERENCES Classes(class_id) ON DELETE CASCADE
);

GRANT SELECT, INSERT, UPDATE ON Attandance_Tracker.Excusal_Requests TO 'attendance_app'@'localhost';
FLUSH PRIVILEGES;
