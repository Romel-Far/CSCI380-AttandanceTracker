from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from DatabaseConnection import export_to_file, get_audit_logs, get_class_summary, get_connection


class RegistrarPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        self.setup_dialogs()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(6)
        layout.addLayout(self.make_header())
        layout.addLayout(self.make_search_bar())

        self.people_table = QTableWidget(0, 4)
        self.people_table.setHorizontalHeaderLabels(["ID", "Name", "Email", "Grade / Department"])
        self.people_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.people_table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.people_table, 2)

        layout.addWidget(QLabel("Class Attendance Oversight (< 75% flagged):"))
        self.class_table = QTableWidget(0, 4)
        self.class_table.setHorizontalHeaderLabels(["Class", "Professor", "Attendance %", "Present / Total"])
        self.class_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.class_table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.class_table, 2)

        layout.addLayout(self.make_action_row())
        self.status = QLabel("")
        layout.addWidget(self.status)

    def make_header(self):
        row = QHBoxLayout()
        self.welcome = QLabel("Registrar Dashboard")
        self.welcome.setStyleSheet("font-size: 16px; font-weight: bold;")
        self.logout_button = QPushButton("Log out")
        row.addWidget(self.welcome)
        row.addStretch()
        row.addWidget(self.logout_button)
        return row

    def make_search_bar(self):
        row = QHBoxLayout()
        self.search_type = QComboBox()
        self.search_type.addItems(["Students", "Professors"])
        self.search_type.currentTextChanged.connect(self.search_people)
        self.search_text = QLineEdit()
        self.search_text.setPlaceholderText("Search by name, ID, or email")
        self.search_text.returnPressed.connect(self.search_people)
        search_btn = QPushButton("Search")
        search_btn.clicked.connect(self.search_people)
        row.addWidget(self.search_type)
        row.addWidget(self.search_text, 1)
        row.addWidget(search_btn)
        return row

    def make_action_row(self):
        row = QHBoxLayout()
        self.schedule_btn = QPushButton("Adjust Schedule")
        self.create_class_btn = QPushButton("Create Class")
        self.audit_btn = QPushButton("View Audit Logs")
        self.export_btn = QPushButton("Export Master Report")
        row.addWidget(self.schedule_btn)
        row.addWidget(self.create_class_btn)
        row.addWidget(self.audit_btn)
        row.addWidget(self.export_btn)
        return row

    def setup_dialogs(self):
        self.schedule_dialog = QDialog(self)
        self.schedule_dialog.setWindowTitle("Adjust Student Schedule")
        s_form = QFormLayout(self.schedule_dialog)
        self.student_id = QSpinBox()
        self.student_id.setRange(1, 2147483647)
        self.class_id = QComboBox()
        enroll_btn = QPushButton("Add student to class")
        enroll_btn.clicked.connect(self.enroll_student)
        s_form.addRow("Student ID", self.student_id)
        s_form.addRow("Class", self.class_id)
        s_form.addRow(enroll_btn)

        self.create_dialog = QDialog(self)
        self.create_dialog.setWindowTitle("Create Class")
        c_form = QFormLayout(self.create_dialog)
        self.class_name = QLineEdit()
        self.class_level = QSpinBox()
        self.class_level.setRange(1, 12)
        self.class_size = QSpinBox()
        self.class_size.setRange(1, 500)
        self.professor_id = QComboBox()
        create_btn = QPushButton("Create class")
        create_btn.clicked.connect(self.create_class)
        c_form.addRow("Name", self.class_name)
        c_form.addRow("Grade level", self.class_level)
        c_form.addRow("Capacity", self.class_size)
        c_form.addRow("Professor", self.professor_id)
        c_form.addRow(create_btn)

        self.schedule_btn.clicked.connect(self.schedule_dialog.show)
        self.create_class_btn.clicked.connect(self.create_dialog.show)
        self.audit_btn.clicked.connect(self.show_audit_logs)
        self.export_btn.clicked.connect(self.export_master_report)

    def db_conn(self):
        conn = get_connection()
        if not conn or not conn.is_connected():
            raise RuntimeError("Could not connect to the attendance database.")
        return conn

    def show_error(self, error):
        self.status.setText(str(error))
        QMessageBox.warning(self, "Registrar", str(error))

    def load_dashboard(self, username):
        self.welcome.setText(f"Registrar Dashboard — {username}")
        self.refresh_lists()
        self.search_people()

    def refresh_lists(self):
        try:
            conn = self.db_conn()
            cur = conn.cursor()
            cur.execute("SELECT class_id, class_name FROM Classes ORDER BY class_name")
            self.class_id.clear()
            for cid, name in cur.fetchall():
                self.class_id.addItem(f"{cid} — {name}", cid)
            cur.execute("SELECT professor_id, professor_name FROM Professors ORDER BY professor_name")
            self.professor_id.clear()
            for pid, name in cur.fetchall():
                self.professor_id.addItem(f"{pid} — {name}", pid)
            cur.close()
            self.load_class_summary()
        except Exception as error:
            self.status.setText(f"Database setup needed: {error}")

    def load_class_summary(self):
        summary = get_class_summary()
        self.class_table.setRowCount(len(summary))
        for r, row in enumerate(summary):
            flag = " [LOW]" if row["low_flag"] else ""
            pct_text = f"{row['rate_pct']}%{flag}" if row["total_records"] > 0 else "No Records"
            counts = f"{row['present_records'] or 0} / {row['total_records'] or 0}"
            self.class_table.setItem(r, 0, QTableWidgetItem(str(row["class_name"])))
            self.class_table.setItem(r, 1, QTableWidgetItem(str(row["professor_name"])))
            self.class_table.setItem(r, 2, QTableWidgetItem(pct_text))
            self.class_table.setItem(r, 3, QTableWidgetItem(counts))

    def search_people(self):
        try:
            conn = self.db_conn()
            cur = conn.cursor()
            term = f"%{self.search_text.text().strip()}%"
            if self.search_type.currentText() == "Students":
                cur.execute(
                    """SELECT student_id, student_name, student_email, grade_level
                       FROM Students WHERE CAST(student_id AS CHAR) LIKE %s
                       OR student_name LIKE %s OR student_email LIKE %s ORDER BY student_name""",
                    (term, term, term),
                )
            else:
                cur.execute(
                    """SELECT professor_id, professor_name, professor_email, department
                       FROM Professors WHERE CAST(professor_id AS CHAR) LIKE %s
                       OR professor_name LIKE %s OR professor_email LIKE %s ORDER BY professor_name""",
                    (term, term, term),
                )
            rows = cur.fetchall()
            cur.close()
            self.people_table.setRowCount(len(rows))
            for r, row in enumerate(rows):
                for c, val in enumerate(row):
                    self.people_table.setItem(r, c, QTableWidgetItem("" if val is None else str(val)))
            self.status.setText(f"Found {len(rows)} record(s).")
        except Exception as error:
            self.show_error(error)

    def enroll_student(self):
        if self.class_id.currentData() is None:
            self.show_error("Create or select a class first.")
            return
        try:
            conn = self.db_conn()
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO StudentClasses (student_id, class_id) VALUES (%s, %s)",
                (self.student_id.value(), self.class_id.currentData()),
            )
            conn.commit()
            cur.close()
            self.status.setText("Student schedule updated.")
        except Exception as error:
            self.show_error(error)

    def create_class(self):
        name = self.class_name.text().strip()
        if not name:
            self.show_error("Enter a class name.")
            return
        if self.professor_id.currentData() is None:
            self.show_error("Add a professor before creating a class.")
            return
        try:
            conn = self.db_conn()
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO Classes (class_name, class_level, size, professor_id) VALUES (%s, %s, %s, %s)",
                (name, self.class_level.value(), self.class_size.value(), self.professor_id.currentData()),
            )
            conn.commit()
            cur.close()
            self.class_name.clear()
            self.refresh_lists()
            self.status.setText("Class created.")
        except Exception as error:
            self.show_error(error)

    def show_audit_logs(self):
        # read-only popup for immutable Audit_Logs
        logs = get_audit_logs()
        dlg = QDialog(self)
        dlg.setWindowTitle("Audit Logs (Read-Only)")
        dlg.resize(700, 380)
        layout = QVBoxLayout(dlg)
        table = QTableWidget(len(logs), 7)
        table.setHorizontalHeaderLabels(["Audit ID", "Log ID", "Student ID", "Actor ID", "Role", "Old -> New", "Timestamp"])
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.horizontalHeader().setStretchLastSection(True)
        for r, row in enumerate(logs):
            table.setItem(r, 0, QTableWidgetItem(str(row["audit_id"])))
            table.setItem(r, 1, QTableWidgetItem(str(row["log_id"])))
            table.setItem(r, 2, QTableWidgetItem(str(row["student_id"])))
            table.setItem(r, 3, QTableWidgetItem(str(row["actor_user_id"])))
            table.setItem(r, 4, QTableWidgetItem(str(row["actor_role"])))
            table.setItem(r, 5, QTableWidgetItem(f"{row['old_status']} -> {row['new_status']}"))
            table.setItem(r, 6, QTableWidgetItem(str(row["changed_at"])))
        layout.addWidget(table)
        dlg.exec()

    def export_master_report(self):
        summary = get_class_summary()
        path, _ = QFileDialog.getSaveFileName(
            self, "Export Master Report", "master_attendance_summary.csv", "CSV (*.csv);;Excel (*.xlsx)"
        )
        if not path:
            return
        try:
            export_to_file(summary, path)
            QMessageBox.information(self, "Export Complete", f"Saved {len(summary)} classes to:\n{path}")
        except Exception as err:
            self.show_error(err)
