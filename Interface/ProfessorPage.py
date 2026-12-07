import cv2
from PyQt6.QtCore import QDate, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from DatabaseConnection import (
    ATTENDANCE_STATUSES,
    export_to_file,
    get_class_roster,
    get_professor_classes,
    get_professor_excusal_inbox,
    record_qr_checkin,
    resolve_excusal_request,
    save_attendance_status,
)
from QR.qr_generator import parse_student_qr_data
from QR.qr_scanner import ScanCooldown, draw_qr_box, scan_frame


class ProfessorPage(QWidget):
    logout_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.professor_id = 0
        self.professor_name = ""
        self.cap = None
        # webcam timer runs every 30ms so the UI stays responsive
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.read_camera_frame)
        self.cooldown = ScanCooldown(cooldown_seconds=3)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 18, 24, 18)
        layout.setSpacing(12)
        layout.addLayout(self.make_header())
        layout.addLayout(self.make_controls())
        layout.addLayout(self.make_main_columns(), 1)
        self.status_label = QLabel("Ready.")
        layout.addWidget(self.status_label)

    def make_header(self):
        row = QHBoxLayout()
        self.welcome = QLabel("Professor Dashboard")
        self.welcome.setObjectName("TitleLabel")
        logout_btn = QPushButton("Log out")
        logout_btn.setObjectName("SecondaryBtn")
        logout_btn.clicked.connect(self.handle_logout)
        row.addWidget(self.welcome)
        row.addStretch()
        row.addWidget(logout_btn)
        return row

    def make_controls(self):
        row = QHBoxLayout()
        self.class_combo = QComboBox()
        self.class_combo.setMinimumWidth(240)
        self.class_combo.currentIndexChanged.connect(self.refresh_roster)
        self.date_edit = QDateEdit(QDate.currentDate())
        self.date_edit.setCalendarPopup(True)
        self.date_edit.dateChanged.connect(self.refresh_roster)
        export_btn = QPushButton("Export CSV / XLSX")
        export_btn.clicked.connect(self.export_roster)
        row.addWidget(QLabel("Class:"))
        row.addWidget(self.class_combo)
        row.addSpacing(12)
        row.addWidget(QLabel("Date:"))
        row.addWidget(self.date_edit)
        row.addStretch()
        row.addWidget(export_btn)
        return row

    def make_main_columns(self):
        cols = QHBoxLayout()
        cols.setSpacing(14)

        # column 1: roll call roster
        roster_card = QFrame()
        roster_card.setObjectName("CardFrame")
        rl = QVBoxLayout(roster_card)
        r_title = QLabel("Class Roll Call")
        r_title.setObjectName("SectionLabel")
        self.roster_table = QTableWidget(0, 4)
        self.roster_table.setHorizontalHeaderLabels(["ID", "Student", "Status", "Set Status"])
        self.roster_table.setAlternatingRowColors(True)
        self.roster_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.roster_table.verticalHeader().setDefaultSectionSize(40)
        self.roster_table.horizontalHeader().setStretchLastSection(True)
        rl.addWidget(r_title)
        rl.addWidget(self.roster_table)
        cols.addWidget(roster_card, 3)

        # column 2: webcam QR scanner
        cam_card = QFrame()
        cam_card.setObjectName("CardFrame")
        cl = QVBoxLayout(cam_card)
        c_title = QLabel("QR Webcam Scanner")
        c_title.setObjectName("SectionLabel")
        cam_btns = QHBoxLayout()
        self.start_btn = QPushButton("Start Scanner")
        self.stop_btn = QPushButton("Stop")
        self.stop_btn.setObjectName("SecondaryBtn")
        self.stop_btn.setEnabled(False)
        self.start_btn.clicked.connect(self.start_camera)
        self.stop_btn.clicked.connect(self.stop_camera)
        cam_btns.addWidget(self.start_btn)
        cam_btns.addWidget(self.stop_btn)
        self.cam_label = QLabel("Camera Off")
        self.cam_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cam_label.setMinimumSize(280, 220)
        self.cam_status = QLabel("Camera idle")
        cl.addWidget(c_title)
        cl.addLayout(cam_btns)
        cl.addWidget(self.cam_label, 1)
        cl.addWidget(self.cam_status)
        cols.addWidget(cam_card, 2)

        # column 3: absence contest inbox side panel
        inbox_card = QFrame()
        inbox_card.setObjectName("CardFrame")
        il = QVBoxLayout(inbox_card)
        self.inbox_title = QLabel("Absence Requests Inbox (0)")
        self.inbox_title.setObjectName("SectionLabel")
        self.inbox_scroll = QScrollArea()
        self.inbox_scroll.setWidgetResizable(True)
        self.inbox_container = QWidget()
        self.inbox_layout = QVBoxLayout(self.inbox_container)
        self.inbox_layout.setSpacing(8)
        self.inbox_scroll.setWidget(self.inbox_container)
        il.addWidget(self.inbox_title)
        il.addWidget(self.inbox_scroll)
        cols.addWidget(inbox_card, 2)
        return cols

    def load_professor(self, professor_id, professor_name):
        self.professor_id = professor_id
        self.professor_name = professor_name
        self.welcome.setText(f"Professor Dashboard - {professor_name}")
        self.class_combo.blockSignals(True)
        self.class_combo.clear()
        for cls in get_professor_classes(professor_id):
            self.class_combo.addItem(f"{cls['class_name']} (Gr {cls['class_level']})", cls["class_id"])
        self.class_combo.blockSignals(False)
        self.refresh_roster()
        self.refresh_inbox()

    def current_class_and_date(self):
        return self.class_combo.currentData(), self.date_edit.date().toString("yyyy-MM-dd")

    def refresh_roster(self):
        class_id, day = self.current_class_and_date()
        if class_id is None:
            self.roster_table.setRowCount(0)
            return
        rows = get_class_roster(class_id, day)
        self.roster_table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            self.roster_table.setItem(r, 0, QTableWidgetItem(str(row["student_id"])))
            self.roster_table.setItem(r, 1, QTableWidgetItem(str(row["student_name"])))
            self.roster_table.setItem(r, 2, QTableWidgetItem(str(row["status"])))
            self.roster_table.setCellWidget(r, 3, self.make_status_dropdown(row["student_id"], row["status"]))

    def make_status_dropdown(self, student_id, current_status):
        combo = QComboBox()
        combo.addItem("Select...")
        combo.addItems(list(ATTENDANCE_STATUSES))
        if current_status in ATTENDANCE_STATUSES:
            combo.setCurrentText(current_status)
        combo.currentTextChanged.connect(lambda val, sid=student_id: self.on_status_changed(sid, val))
        return combo

    def on_status_changed(self, student_id, new_status):
        if new_status not in ATTENDANCE_STATUSES:
            return
        class_id, day = self.current_class_and_date()
        if class_id is None:
            return
        ok, msg = save_attendance_status(student_id, class_id, new_status, self.professor_id, "Professor", day)
        self.status_label.setText(msg)
        if ok:
            self.refresh_roster()
        else:
            QMessageBox.warning(self, "Attendance Update", msg)

    def refresh_inbox(self):
        while self.inbox_layout.count():
            item = self.inbox_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        requests = get_professor_excusal_inbox(self.professor_id)
        self.inbox_title.setText(f"Absence Requests Inbox ({len(requests)})")
        if not requests:
            self.inbox_layout.addWidget(QLabel("No pending requests."))
            self.inbox_layout.addStretch()
            return

        for req in requests:
            card = QFrame()
            card.setStyleSheet("background-color: #0f172a; border: 1px solid #334155; border-radius: 8px; padding: 8px;")
            cl = QVBoxLayout(card)
            header = QLabel(f"<b>{req['student_name']}</b> ({req['class_name']})")
            meta = QLabel(f"{req['attendance_date']} | {req['current_status']} | <i>{req['reason_category']}</i>")
            body = QLabel(req["explanation"])
            body.setWordWrap(True)

            btns = QHBoxLayout()
            app_btn = QPushButton("Approve (Excused)")
            app_btn.setObjectName("SuccessBtn")
            deny_btn = QPushButton("Deny")
            deny_btn.setObjectName("DangerBtn")
            app_btn.clicked.connect(lambda _, rid=req["request_id"]: self.handle_excusal(rid, True))
            deny_btn.clicked.connect(lambda _, rid=req["request_id"]: self.handle_excusal(rid, False))
            btns.addWidget(app_btn)
            btns.addWidget(deny_btn)

            cl.addWidget(header)
            cl.addWidget(meta)
            cl.addWidget(body)
            cl.addLayout(btns)
            self.inbox_layout.addWidget(card)
        self.inbox_layout.addStretch()

    def handle_excusal(self, request_id, approve):
        ok, msg = resolve_excusal_request(request_id, self.professor_id, approve)
        self.status_label.setText(msg)
        if ok:
            self.refresh_inbox()
            self.refresh_roster()
        else:
            QMessageBox.warning(self, "Inbox", msg)

    def start_camera(self):
        if self.class_combo.currentData() is None:
            QMessageBox.warning(self, "Scanner", "Pick a class first.")
            return
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            self.cam_status.setText("Could not open webcam.")
            return
        self.timer.start(30)
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.cam_status.setText("Scanning for student QR badges...")

    def stop_camera(self):
        self.timer.stop()
        if self.cap:
            self.cap.release()
            self.cap = None
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.cam_label.setText("Camera Off")
        self.cam_status.setText("Camera idle")

    def read_camera_frame(self):
        if not self.cap:
            return
        ret, frame = self.cap.read()
        if not ret:
            return
        data, points = scan_frame(frame)
        if points is not None:
            draw_qr_box(frame, points)
        if data:
            self.handle_qr_scan(data)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        qimg = QImage(rgb.data, w, h, ch * w, QImage.Format.Format_RGB888)
        self.cam_label.setPixmap(QPixmap.fromImage(qimg).scaled(320, 240, Qt.AspectRatioMode.KeepAspectRatio))

    def handle_qr_scan(self, data):
        info = parse_student_qr_data(data)
        if not info or not self.cooldown.can_scan(info["student_id"]):
            return
        class_id, day = self.current_class_and_date()
        if class_id is None:
            return
        ok, msg = record_qr_checkin(info["student_id"], class_id, day)
        self.cam_status.setText(f"{info['student_name']}: {msg}")
        self.status_label.setText(f"QR Scan -> {info['student_name']}: {msg}")
        if ok:
            self.refresh_roster()

    def export_roster(self):
        class_id, day = self.current_class_and_date()
        if class_id is None:
            return
        rows = get_class_roster(class_id, day)
        path, _ = QFileDialog.getSaveFileName(self, "Export Attendance", f"attendance_class_{class_id}_{day}.csv", "CSV (*.csv);;Excel (*.xlsx)")
        if not path:
            return
        try:
            export_to_file(rows, path)
            QMessageBox.information(self, "Export Complete", f"Saved {len(rows)} rows to:\n{path}")
        except Exception as err:
            QMessageBox.warning(self, "Export Error", str(err))

    def handle_logout(self):
        self.stop_camera()
        self.logout_requested.emit()
