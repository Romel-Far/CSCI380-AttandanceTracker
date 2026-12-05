from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTableWidget, QTableWidgetItem, QComboBox, QSpinBox, QMessageBox,
    QGroupBox, QFormLayout, QDialog)
from DatabaseConnection import get_connection


class RegistrarPage(QWidget):
    """Registrar tools for searching people, reviewing attendance, and managing schedules/classes."""
    def __init__(self, parent=None):
        super().__init__()
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(10)
        header = QHBoxLayout()
        self.welcome = QLabel("Registrar Dashboard")
        self.welcome.setStyleSheet("font-size: 20px; font-weight: bold;")
        self.logout_button = QPushButton("Log out")
        header.addWidget(self.welcome)
        header.addStretch()
        header.addWidget(self.logout_button)
        root.addLayout(header)

        search_row = QHBoxLayout()
        self.search_type = QComboBox()
        self.search_type.addItems(["Students", "Professors"])
        self.search_text = QLineEdit()
        self.search_text.setPlaceholderText("Search by name, ID, or email")
        self.search_button = QPushButton("Search")
        self.search_button.clicked.connect(self.search_people)
        self.search_text.returnPressed.connect(self.search_people)
        search_row.addWidget(self.search_type)
        search_row.addWidget(self.search_text, 1)
        search_row.addWidget(self.search_button)
        root.addLayout(search_row)

        self.people_table = QTableWidget(0, 4)
        self.people_table.setHorizontalHeaderLabels(["ID", "Name", "Email", "Grade / Department"])
        self.people_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.people_table.horizontalHeader().setStretchLastSection(True)
        root.addWidget(self.people_table, 2)

        root.addWidget(QLabel("Classes with lowest recorded attendance"))
        self.low_attendance = QTableWidget(0, 4)
        self.low_attendance.setHorizontalHeaderLabels(["Class", "Professor", "Attendance %", "Present / Records"])
        self.low_attendance.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.low_attendance.horizontalHeader().setStretchLastSection(True)
        root.addWidget(self.low_attendance, 1)

        action_row = QHBoxLayout()
        self.adjust_schedule_button = QPushButton("Adjust Student Schedule")
        self.create_class_button = QPushButton("Create Class")
        action_row.addWidget(self.adjust_schedule_button)
        action_row.addWidget(self.create_class_button)
        root.addLayout(action_row)

        self.schedule_dialog = QDialog(self)
        self.schedule_dialog.setWindowTitle("Adjust Student Schedule")
        schedule_layout = QFormLayout(self.schedule_dialog)
        self.student_id = QSpinBox()
        self.student_id.setRange(1, 2147483647)
        self.class_id = QComboBox()
        self.enroll_button = QPushButton("Add student to class")
        self.enroll_button.clicked.connect(self.enroll_student)
        schedule_layout.addRow("Student ID", self.student_id)
        schedule_layout.addRow("Class", self.class_id)
        schedule_layout.addRow(self.enroll_button)

        self.create_dialog = QDialog(self)
        self.create_dialog.setWindowTitle("Create Class")
        create_form = QFormLayout(self.create_dialog)
        self.class_name = QLineEdit()
        self.class_name.setPlaceholderText("Class name")
        self.class_level = QSpinBox()
        self.class_level.setRange(1, 12)
        self.class_size = QSpinBox()
        self.class_size.setRange(1, 500)
        self.professor_id = QComboBox()
        self.create_button = QPushButton("Create class")
        self.create_button.clicked.connect(self.create_class)
        create_form.addRow("Name", self.class_name)
        create_form.addRow("Grade level", self.class_level)
        create_form.addRow("Capacity", self.class_size)
        create_form.addRow("Professor", self.professor_id)
        create_form.addRow(self.create_button)

        self.adjust_schedule_button.clicked.connect(self.schedule_dialog.show)
        self.create_class_button.clicked.connect(self.create_dialog.show)
        self.status = QLabel("")
        root.addWidget(self.status)
        self.refresh_lists()

    def _connection(self):
        conn = get_connection()
        if not conn or not conn.is_connected():
            raise RuntimeError("Could not connect to the attendance database.")
        return conn

    def _show_error(self, error):
        self.status.setText(str(error))
        QMessageBox.warning(self, "Registrar", str(error))

    def refresh_lists(self):
        try:
            conn = self._connection()
            cur = conn.cursor()
            cur.execute("SELECT class_id, class_name FROM Classes ORDER BY class_name")
            self.class_id.clear()
            for cid, name in cur.fetchall():
                self.class_id.addItem(f"{cid} — {name}", cid)
            cur.execute("SELECT professor_id, professor_name FROM Professors ORDER BY professor_name")
            self.professor_id.clear()
            for pid, name in cur.fetchall():
                self.professor_id.addItem(f"{pid} — {name}", pid)
            cur.execute("""SELECT c.class_name, COALESCE(p.professor_name, 'Unassigned'),
                COALESCE(ROUND(100 * SUM(a.student_confirmation = TRUE) /
                    NULLIF(COUNT(a.Attendance_id), 0), 1), 0),
                CONCAT(COALESCE(SUM(a.student_confirmation = TRUE), 0), ' / ', COUNT(a.Attendance_id))
                FROM Classes c LEFT JOIN Professors p ON p.professor_id=c.professor_id
                LEFT JOIN Attandance a ON a.class_id=c.class_id
                GROUP BY c.class_id, c.class_name, p.professor_name
                ORDER BY COALESCE(SUM(a.student_confirmation = TRUE) /
                    NULLIF(COUNT(a.Attendance_id), 0), 0) ASC LIMIT 10""")
            rows = cur.fetchall()
            self.low_attendance.setRowCount(len(rows))
            for r, row in enumerate(rows):
                for col, value in enumerate(row):
                    self.low_attendance.setItem(r, col, QTableWidgetItem(str(value)))
            cur.close()
        except Exception as error:
            self.status.setText(f"Database setup needed: {error}")

    def search_people(self):
        try:
            conn = self._connection()
            cur = conn.cursor()
            term = f"%{self.search_text.text().strip()}%"
            if self.search_type.currentText() == "Students":
                cur.execute("""SELECT student_id, student_name, student_email, grade_level
                    FROM Students WHERE CAST(student_id AS CHAR) LIKE %s
                    OR student_name LIKE %s OR student_email LIKE %s ORDER BY student_name""",
                    (term, term, term))
            else:
                cur.execute("""SELECT professor_id, professor_name, professor_email, department
                    FROM Professors WHERE CAST(professor_id AS CHAR) LIKE %s
                    OR professor_name LIKE %s OR professor_email LIKE %s ORDER BY professor_name""",
                    (term, term, term))
            rows = cur.fetchall()
            self.people_table.setRowCount(len(rows))
            for r, row in enumerate(rows):
                for c, value in enumerate(row):
                    self.people_table.setItem(r, c, QTableWidgetItem(str(value if value is not None else "")))
            cur.close()
            self.status.setText(f"Found {len(rows)} record(s).")
        except Exception as error:
            self._show_error(error)

    def enroll_student(self):
        if self.class_id.currentData() is None:
            self._show_error("Create or select a class first.")
            return
        try:
            conn = self._connection()
            cur = conn.cursor()
            cur.execute("INSERT INTO StudentClasses (student_id, class_id) VALUES (%s, %s)",
                        (self.student_id.value(), self.class_id.currentData()))
            conn.commit()
            cur.close()
            self.status.setText("Student schedule updated.")
        except Exception as error:
            self._show_error(error)

    def create_class(self):
        name = self.class_name.text().strip()
        if not name:
            self._show_error("Enter a class name.")
            return
        if self.professor_id.currentData() is None:
            self._show_error("Add a professor before creating a class.")
            return
        try:
            conn = self._connection()
            cur = conn.cursor()
            cur.execute("""INSERT INTO Classes (class_name, class_level, size, professor_id)
                VALUES (%s, %s, %s, %s)""",
                (name, self.class_level.value(), self.class_size.value(), self.professor_id.currentData()))
            conn.commit()
            cur.close()
            self.class_name.clear()
            self.refresh_lists()
            self.status.setText("Class created.")
        except Exception as error:
            self._show_error(error)
