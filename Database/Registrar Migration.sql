-- Run once after Attendance Tracker.sql to add student schedules and per-class/date attendance.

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

-- Sample enrollments for seeded students (1-7) and classes (1-7).
-- INSERT IGNORE makes it safe to re-run.
INSERT IGNORE INTO StudentClasses (student_id, class_id) VALUES
    (1, 1),
    (1, 2),
    (2, 1),
    (2, 3),
    (3, 2),
    (3, 4),
    (4, 3),
    (4, 5),
    (5, 4),
    (5, 6),
    (6, 5),
    (6, 7),
    (7, 6),
    (7, 7);

-- Sample attendance for today; skips rows that already exist.
INSERT INTO Attandance
    (student_id, class_id, attendance_date, student_confirmation, professor_confirmation)
SELECT sample.student_id, sample.class_id, CURRENT_DATE,
       sample.student_confirmation, sample.professor_confirmation
FROM (
    SELECT 1 AS student_id, 1 AS class_id, 1 AS student_confirmation, 1 AS professor_confirmation
    UNION ALL SELECT 1, 2, 1, 1
    UNION ALL SELECT 2, 1, 1, 1
    UNION ALL SELECT 2, 3, 0, 0
    UNION ALL SELECT 3, 2, 1, 1
    UNION ALL SELECT 3, 4, 1, 0
    UNION ALL SELECT 4, 3, 0, 0
    UNION ALL SELECT 4, 5, 1, 1
    UNION ALL SELECT 5, 4, 1, 1
    UNION ALL SELECT 5, 6, 0, 0
    UNION ALL SELECT 6, 5, 1, 1
    UNION ALL SELECT 6, 7, 1, 1
    UNION ALL SELECT 7, 6, 1, 0
    UNION ALL SELECT 7, 7, 1, 1
) AS sample
WHERE NOT EXISTS (
    SELECT 1
    FROM Attandance existing
    WHERE existing.student_id = sample.student_id
      AND existing.class_id = sample.class_id
      AND existing.attendance_date = CURRENT_DATE
);
