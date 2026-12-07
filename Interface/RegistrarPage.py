from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from DatabaseConnection import export_to_file, get_audit_logs, get_class_roster, get_class_summary
from RegistrarData import (
    create_class,
    create_professor_account,
    create_student_account,
    enroll_student,
    get_all_classes,
    get_all_professors,
    get_student_enrollments,
    search_people,
    unenroll_student,
)


class RegistrarPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.selected_student_id = None
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 18, 24, 18)
        layout.setSpacing(12)
        layout.addLayout(self.make_header())

        self.tabs = QTabWidget()
        self.tabs.addTab(self.make_people_tab(), "Students & Schedules")
        self.tabs.addTab(self.make_classes_tab(), "Classes & Rosters")
        self.tabs.addTab(self.make_oversight_tab(), "Oversight & Audit Logs")
        layout.addWidget(self.tabs, 1)

        self.status = QLabel("Ready.")
        layout.addWidget(self.status)

    def make_header(self):
        row = QHBoxLayout()
        self.welcome = QLabel("Registrar Dashboard")
        self.welcome.setObjectName("TitleLabel")
        self.logout_button = QPushButton("Log out")
        self.logout_button.setObjectName("SecondaryBtn")
        row.addWidget(self.welcome)
        row.addStretch()
        row.addWidget(self.logout_button)
        return row

    def make_people_tab(self):
        tab = QWidget()
        split = QHBoxLayout(tab)
        split.setSpacing(14)

        # left: search students or professors + add user buttons
        left_card = QFrame()
        left_card.setObjectName("CardFrame")
        ll = QVBoxLayout(left_card)
        bar = QHBoxLayout()
        self.search_type = QComboBox()
        self.search_type.addItems(["Students", "Professors"])
        self.search_type.currentTextChanged.connect(self.refresh_people)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search by name, ID, or email")
        self.search_input.returnPressed.connect(self.refresh_people)
        add_student_btn = QPushButton("+ Add Student")
        add_prof_btn = QPushButton("+ Add Professor")
        add_student_btn.clicked.connect(self.open_add_student_dialog)
        add_prof_btn.clicked.connect(self.open_add_professor_dialog)
        bar.addWidget(self.search_type)
        bar.addWidget(self.search_input, 1)
        bar.addWidget(add_student_btn)
        bar.addWidget(add_prof_btn)

        self.people_table = QTableWidget(0, 4)
        self.people_table.setHorizontalHeaderLabels(["ID", "Name", "Email", "Grade / Dept"])
        self.people_table.setAlternatingRowColors(True)
        self.people_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.people_table.verticalHeader().setDefaultSectionSize(38)
        self.people_table.horizontalHeader().setStretchLastSection(True)
        self.people_table.cellClicked.connect(self.on_person_clicked)
        ll.addLayout(bar)
        ll.addWidget(self.people_table)
        split.addWidget(left_card, 3)

        # right: selected student's schedule & quick enrollment
        right_card = QFrame()
        right_card.setObjectName("CardFrame")
        rl = QVBoxLayout(right_card)
        self.schedule_title = QLabel("Select a student to manage schedule")
        self.schedule_title.setObjectName("SectionLabel")

        enroll_bar = QHBoxLayout()
        self.enroll_class_combo = QComboBox()
        enroll_btn = QPushButton("Add to Class")
        enroll_btn.clicked.connect(self.handle_enroll)
        enroll_bar.addWidget(self.enroll_class_combo, 1)
        enroll_bar.addWidget(enroll_btn)

        self.schedule_table = QTableWidget(0, 4)
        self.schedule_table.setHorizontalHeaderLabels(["Class ID", "Class Name", "Professor", "Action"])
        self.schedule_table.setAlternatingRowColors(True)
        self.schedule_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.schedule_table.verticalHeader().setDefaultSectionSize(38)
        self.schedule_table.horizontalHeader().setStretchLastSection(True)
        rl.addWidget(self.schedule_title)
        rl.addLayout(enroll_bar)
        rl.addWidget(self.schedule_table)
        split.addWidget(right_card, 2)
        return tab

    def make_classes_tab(self):
        tab = QWidget()
        split = QHBoxLayout(tab)
        split.setSpacing(14)

        left_card = QFrame()
        left_card.setObjectName("CardFrame")
        ll = QVBoxLayout(left_card)
        top = QHBoxLayout()
        c_title = QLabel("All Classes")
        c_title.setObjectName("SectionLabel")
        add_cls_btn = QPushButton("+ Create Class")
        add_cls_btn.clicked.connect(self.open_create_class_dialog)
        top.addWidget(c_title)
        top.addStretch()
        top.addWidget(add_cls_btn)

        self.all_classes_table = QTableWidget(0, 5)
        self.all_classes_table.setHorizontalHeaderLabels(["ID", "Class Name", "Level", "Size", "Professor"])
        self.all_classes_table.setAlternatingRowColors(True)
        self.all_classes_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.all_classes_table.verticalHeader().setDefaultSectionSize(38)
        self.all_classes_table.horizontalHeader().setStretchLastSection(True)
        self.all_classes_table.cellClicked.connect(self.on_class_clicked)
        ll.addLayout(top)
        ll.addWidget(self.all_classes_table)
        split.addWidget(left_card, 3)

        right_card = QFrame()
        right_card.setObjectName("CardFrame")
        rl = QVBoxLayout(right_card)
        self.roster_title = QLabel("Click a class to view today's roster")
        self.roster_title.setObjectName("SectionLabel")
        self.class_roster_table = QTableWidget(0, 3)
        self.class_roster_table.setHorizontalHeaderLabels(["Student ID", "Name", "Today's Status"])
        self.class_roster_table.setAlternatingRowColors(True)
        self.class_roster_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.class_roster_table.verticalHeader().setDefaultSectionSize(38)
        self.class_roster_table.horizontalHeader().setStretchLastSection(True)
        rl.addWidget(self.roster_title)
        rl.addWidget(self.class_roster_table)
        split.addWidget(right_card, 2)
        return tab

    def make_oversight_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(12)

        top = QHBoxLayout()
        o_title = QLabel("Class Attendance Oversight (< 75% flagged)")
        o_title.setObjectName("SectionLabel")
        export_btn = QPushButton("Export Master Report (CSV / XLSX)")
        export_btn.clicked.connect(self.export_master_report)
        top.addWidget(o_title)
        top.addStretch()
        top.addWidget(export_btn)
        layout.addLayout(top)

        self.class_summary_table = QTableWidget(0, 4)
        self.class_summary_table.setHorizontalHeaderLabels(["Class", "Professor", "Attendance %", "Present / Total"])
        self.class_summary_table.setAlternatingRowColors(True)
        self.class_summary_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.class_summary_table.verticalHeader().setDefaultSectionSize(38)
        self.class_summary_table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.class_summary_table, 1)

        a_title = QLabel("Immutable Audit Logs (Read-Only)")
        a_title.setObjectName("SectionLabel")
        layout.addWidget(a_title)
        self.audit_table = QTableWidget(0, 7)
        self.audit_table.setHorizontalHeaderLabels(["Audit ID", "Log ID", "Student ID", "Actor ID", "Role", "Old -> New", "Timestamp"])
        self.audit_table.setAlternatingRowColors(True)
        self.audit_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.audit_table.verticalHeader().setDefaultSectionSize(36)
        self.audit_table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.audit_table, 1)
        return tab

    def load_dashboard(self, username):
        self.welcome.setText(f"Registrar Dashboard - {username}")
        self.refresh_all()

    def refresh_all(self):
        self.refresh_people()
        self.refresh_classes()
        self.refresh_oversight()

    def refresh_people(self):
        rows = search_people(self.search_type.currentText(), self.search_input.text())
        self.people_table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            self.people_table.setItem(r, 0, QTableWidgetItem(str(row["id"])))
            self.people_table.setItem(r, 1, QTableWidgetItem(str(row["name"])))
            self.people_table.setItem(r, 2, QTableWidgetItem(str(row["email"])))
            self.people_table.setItem(r, 3, QTableWidgetItem(str(row["extra"])))
        self.status.setText(f"Showing {len(rows)} record(s).")

    def on_person_clicked(self, row_idx, _col):
        if self.search_type.currentText() != "Students":
            return
        self.selected_student_id = int(self.people_table.item(row_idx, 0).text())
        name = self.people_table.item(row_idx, 1).text()
        self.schedule_title.setText(f"Schedule for {name} (ID: {self.selected_student_id})")
        self.refresh_student_schedule()

    def refresh_student_schedule(self):
        if self.selected_student_id is None:
            return
        rows = get_student_enrollments(self.selected_student_id)
        self.schedule_table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            self.schedule_table.setItem(r, 0, QTableWidgetItem(str(row["class_id"])))
            self.schedule_table.setItem(r, 1, QTableWidgetItem(str(row["class_name"])))
            self.schedule_table.setItem(r, 2, QTableWidgetItem(str(row["professor_name"])))
            rem_btn = QPushButton("Remove")
            rem_btn.setObjectName("DangerBtn")
            rem_btn.clicked.connect(lambda _, cid=row["class_id"]: self.handle_unenroll(cid))
            self.schedule_table.setCellWidget(r, 3, rem_btn)

    def handle_enroll(self):
        if self.selected_student_id is None:
            QMessageBox.warning(self, "Schedule", "Click a student first.")
            return
        cid = self.enroll_class_combo.currentData()
        if cid is None:
            return
        ok, msg = enroll_student(self.selected_student_id, cid)
        self.status.setText(msg)
        if ok:
            self.refresh_student_schedule()
        else:
            QMessageBox.warning(self, "Schedule", msg)

    def handle_unenroll(self, class_id):
        ok, msg = unenroll_student(self.selected_student_id, class_id)
        self.status.setText(msg)
        if ok:
            self.refresh_student_schedule()

    def refresh_classes(self):
        classes = get_all_classes()
        self.enroll_class_combo.clear()
        self.all_classes_table.setRowCount(len(classes))
        for r, cls in enumerate(classes):
            self.enroll_class_combo.addItem(f"{cls['class_id']} - {cls['class_name']}", cls["class_id"])
            self.all_classes_table.setItem(r, 0, QTableWidgetItem(str(cls["class_id"])))
            self.all_classes_table.setItem(r, 1, QTableWidgetItem(str(cls["class_name"])))
            self.all_classes_table.setItem(r, 2, QTableWidgetItem(str(cls["class_level"])))
            self.all_classes_table.setItem(r, 3, QTableWidgetItem(str(cls["size"])))
            self.all_classes_table.setItem(r, 4, QTableWidgetItem(str(cls["professor_name"])))

    def on_class_clicked(self, row_idx, _col):
        cid = int(self.all_classes_table.item(row_idx, 0).text())
        cname = self.all_classes_table.item(row_idx, 1).text()
        self.roster_title.setText(f"Today's Roster - {cname}")
        rows = get_class_roster(cid)
        self.class_roster_table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            self.class_roster_table.setItem(r, 0, QTableWidgetItem(str(row["student_id"])))
            self.class_roster_table.setItem(r, 1, QTableWidgetItem(str(row["student_name"])))
            self.class_roster_table.setItem(r, 2, QTableWidgetItem(str(row["status"])))

    def refresh_oversight(self):
        summary = get_class_summary()
        self.class_summary_table.setRowCount(len(summary))
        for r, row in enumerate(summary):
            flag = " [LOW]" if row["low_flag"] else ""
            pct = f"{row['rate_pct']}%{flag}" if row["total_records"] > 0 else "No Records"
            counts = f"{row['present_records'] or 0} / {row['total_records'] or 0}"
            self.class_summary_table.setItem(r, 0, QTableWidgetItem(str(row["class_name"])))
            self.class_summary_table.setItem(r, 1, QTableWidgetItem(str(row["professor_name"])))
            self.class_summary_table.setItem(r, 2, QTableWidgetItem(pct))
            self.class_summary_table.setItem(r, 3, QTableWidgetItem(counts))

        logs = get_audit_logs()
        self.audit_table.setRowCount(len(logs))
        for r, row in enumerate(logs):
            self.audit_table.setItem(r, 0, QTableWidgetItem(str(row["audit_id"])))
            self.audit_table.setItem(r, 1, QTableWidgetItem(str(row["log_id"])))
            self.audit_table.setItem(r, 2, QTableWidgetItem(str(row["student_id"])))
            self.audit_table.setItem(r, 3, QTableWidgetItem(str(row["actor_user_id"])))
            self.audit_table.setItem(r, 4, QTableWidgetItem(str(row["actor_role"])))
            self.audit_table.setItem(r, 5, QTableWidgetItem(f"{row['old_status']} -> {row['new_status']}"))
            self.audit_table.setItem(r, 6, QTableWidgetItem(str(row["changed_at"])))

    def open_create_class_dialog(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("Create New Class")
        form = QFormLayout(dlg)
        name_in = QLineEdit()
        level_in = QSpinBox()
        level_in.setRange(1, 12)
        size_in = QSpinBox()
        size_in.setRange(1, 500)
        size_in.setValue(25)
        prof_combo = QComboBox()
        for p in get_all_professors():
            prof_combo.addItem(f"{p['professor_name']} ({p['department']})", p["professor_id"])
        btn = QPushButton("Create Class")
        form.addRow("Class Name:", name_in)
        form.addRow("Grade Level:", level_in)
        form.addRow("Capacity:", size_in)
        form.addRow("Professor:", prof_combo)
        form.addRow(btn)

        def on_save():
            ok, msg = create_class(name_in.text(), level_in.value(), size_in.value(), prof_combo.currentData())
            if ok:
                dlg.accept()
                self.refresh_all()
            else:
                QMessageBox.warning(dlg, "Create Class", msg)

        btn.clicked.connect(on_save)
        dlg.exec()

    def open_add_student_dialog(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("Add Student Account")
        form = QFormLayout(dlg)
        name_in, email_in, pw_in = QLineEdit(), QLineEdit(), QLineEdit("StudentDemo123!")
        grade_in = QSpinBox()
        grade_in.setRange(9, 12)
        btn = QPushButton("Create Student")
        form.addRow("Full Name:", name_in)
        form.addRow("Email:", email_in)
        form.addRow("Grade Level:", grade_in)
        form.addRow("Password:", pw_in)
        form.addRow(btn)

        def on_save():
            ok, msg = create_student_account(name_in.text(), email_in.text(), grade_in.value(), pw_in.text())
            self.status.setText(msg)
            if ok:
                dlg.accept()
                self.refresh_people()
            else:
                QMessageBox.warning(dlg, "Add Student", msg)

        btn.clicked.connect(on_save)
        dlg.exec()

    def open_add_professor_dialog(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("Add Professor Account")
        form = QFormLayout(dlg)
        name_in, email_in, dept_in = QLineEdit(), QLineEdit(), QLineEdit("Computer Science")
        pw_in = QLineEdit("DemoPass123!")
        btn = QPushButton("Create Professor")
        form.addRow("Full Name:", name_in)
        form.addRow("Email:", email_in)
        form.addRow("Department:", dept_in)
        form.addRow("Password:", pw_in)
        form.addRow(btn)

        def on_save():
            ok, msg = create_professor_account(name_in.text(), email_in.text(), dept_in.text(), pw_in.text())
            self.status.setText(msg)
            if ok:
                dlg.accept()
                self.refresh_people()
            else:
                QMessageBox.warning(dlg, "Add Professor", msg)

        btn.clicked.connect(on_save)
        dlg.exec()

    def export_master_report(self):
        summary = get_class_summary()
        path, _ = QFileDialog.getSaveFileName(self, "Export Master Report", "master_attendance_summary.csv", "CSV (*.csv);;Excel (*.xlsx)")
        if not path:
            return
        try:
            export_to_file(summary, path)
            QMessageBox.information(self, "Export Complete", f"Saved {len(summary)} classes to:\n{path}")
        except Exception as err:
            QMessageBox.warning(self, "Export Error", str(err))
