-- Run once after creating the original Attandance_Tracker schema.
-- Supports student schedules and class/date-specific attendance reporting.

CREATE TABLE IF NOT EXISTS StudentClasses (
    enrollment_id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    class_id INT NOT NULL,
    enrolled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_student_class (student_id, class_id),
    CONSTRAINT fk_studentclasses_student FOREIGN KEY (student_id)
        REFERENCES Students(student_id) ON DELETE CASCADE,
    CONSTRAINT fk_studentclasses_class FOREIGN KEY (class_id)
        REFERENCES Classes(class_id) ON DELETE CASCADE
);

ALTER TABLE Attandance
    ADD COLUMN class_id INT NULL,
    ADD COLUMN attendance_date DATE NULL;

ALTER TABLE Attandance
    ADD CONSTRAINT fk_attendance_class FOREIGN KEY (class_id)
        REFERENCES Classes(class_id) ON DELETE CASCADE;

CREATE INDEX idx_attendance_class_date
    ON Attandance(class_id, attendance_date);
