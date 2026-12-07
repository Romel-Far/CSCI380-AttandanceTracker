from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from Charts import ClassBarChartWidget, DonutChartWidget
from DatabaseConnection import (
    get_attendance_stats,
    get_student_attendance,
    get_student_class_breakdown,
    submit_excusal_request,
)
from QR.qr_generator import create_student_qr_data, generate_qr_image, pil_image_to_qpixmap

REASON_CATEGORIES = ("Medical", "Family Emergency", "School Event", "Other")


class StudentPage(QWidget):
    logout_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.student_id = 0
        self.student_name = ""
        self.qr_img = None
        self.qr_pixmap = None
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 18, 24, 18)
        layout.setSpacing(14)

        layout.addLayout(self.make_header())
        layout.addLayout(self.make_top_cards(), 2)
        layout.addWidget(self.make_history_card(), 3)

    def make_header(self):
        row = QHBoxLayout()
        self.welcome = QLabel("Student Dashboard")
        self.welcome.setObjectName("TitleLabel")
        self.warning_label = QLabel("")
        self.warning_label.setObjectName("WarningLabel")
        logout_btn = QPushButton("Log out")
        logout_btn.setObjectName("SecondaryBtn")
        logout_btn.clicked.connect(self.logout_requested.emit)
        row.addWidget(self.welcome)
        row.addSpacing(20)
        row.addWidget(self.warning_label)
        row.addStretch()
        row.addWidget(logout_btn)
        return row

    def make_top_cards(self):
        row = QHBoxLayout()
        row.setSpacing(14)

        # card 1: overall donut chart
        donut_card = QFrame()
        donut_card.setObjectName("CardFrame")
        dl = QVBoxLayout(donut_card)
        d_title = QLabel("Overall Attendance")
        d_title.setObjectName("SectionLabel")
        self.donut_chart = DonutChartWidget()
        self.stats_label = QLabel("")
        self.stats_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        dl.addWidget(d_title)
        dl.addWidget(self.donut_chart, 1)
        dl.addWidget(self.stats_label)
        row.addWidget(donut_card, 1)

        # card 2: per-class bar chart
        bar_card = QFrame()
        bar_card.setObjectName("CardFrame")
        bl = QVBoxLayout(bar_card)
        b_title = QLabel("Attendance by Class")
        b_title.setObjectName("SectionLabel")
        self.bar_chart = ClassBarChartWidget()
        bl.addWidget(b_title)
        bl.addWidget(self.bar_chart, 1)
        row.addWidget(bar_card, 2)

        # card 3: QR badge with Enlarge button for easy phone scanning
        qr_card = QFrame()
        qr_card.setObjectName("CardFrame")
        ql = QVBoxLayout(qr_card)
        q_title = QLabel("My QR Check-In Badge")
        q_title.setObjectName("SectionLabel")
        self.qr_label = QLabel("QR Badge")
        self.qr_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.qr_label.setFixedSize(170, 170)
        self.qr_label.setStyleSheet("background-color: #ffffff; border-radius: 8px; padding: 6px;")

        enlarge_btn = QPushButton("Enlarge QR for Phone")
        enlarge_btn.clicked.connect(self.open_large_qr)
        save_btn = QPushButton("Save PNG")
        save_btn.setObjectName("SecondaryBtn")
        save_btn.clicked.connect(self.save_qr)

        ql.addWidget(q_title, alignment=Qt.AlignmentFlag.AlignCenter)
        ql.addWidget(self.qr_label, alignment=Qt.AlignmentFlag.AlignCenter)
        ql.addWidget(enlarge_btn)
        ql.addWidget(save_btn)
        row.addWidget(qr_card, 1)
        return row

    def make_history_card(self):
        card = QFrame()
        card.setObjectName("CardFrame")
        layout = QVBoxLayout(card)
        title = QLabel("Attendance History (Contest Absent or Tardy Records)")
        title.setObjectName("SectionLabel")
        layout.addWidget(title)

        self.history_table = QTableWidget(0, 5)
        self.history_table.setHorizontalHeaderLabels(["Class", "Date", "Status", "Excusal Request", "Action"])
        self.history_table.setAlternatingRowColors(True)
        self.history_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.history_table.verticalHeader().setDefaultSectionSize(40)
        self.history_table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.history_table)
        return card

    def load_student(self, student_id, student_name):
        self.student_id = student_id
        self.student_name = student_name
        self.welcome.setText(f"Student Dashboard - {student_name} (ID: {student_id})")
        self.load_attendance()
        self.make_qr_badge()

    def load_attendance(self):
        rows = get_student_attendance(self.student_id)
        stats = get_attendance_stats(rows)
        self.donut_chart.set_data(stats["rate_pct"], stats["present"], stats["total"])
        self.bar_chart.set_data(get_student_class_breakdown(rows))
        self.stats_label.setText(f"Present: {stats['present']}  |  Tardy: {stats['tardy']}  |  Absent: {stats['absent']}")
        self.warning_label.setText("WARNING: Attendance below 75%!" if stats["low_flag"] else "")

        self.history_table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            self.history_table.setItem(r, 0, QTableWidgetItem(str(row["class_name"])))
            self.history_table.setItem(r, 1, QTableWidgetItem(str(row["attendance_date"])))
            self.history_table.setItem(r, 2, QTableWidgetItem(str(row["status"])))
            req_status = row["excusal_status"] if row["excusal_status"] != "None" else "-"
            self.history_table.setItem(r, 3, QTableWidgetItem(req_status))
            if row["status"] in ("Absent", "Tardy") and row["excusal_status"] == "None":
                btn = QPushButton("Contest")
                btn.clicked.connect(lambda _, rec=row: self.open_contest_dialog(rec))
                self.history_table.setCellWidget(r, 4, btn)
            else:
                self.history_table.setCellWidget(r, 4, QLabel(""))

    def open_contest_dialog(self, record):
        dlg = QDialog(self)
        dlg.setWindowTitle(f"Contest {record['status']} - {record['class_name']}")
        dlg.setMinimumWidth(420)
        form = QFormLayout(dlg)

        cat_combo = QComboBox()
        cat_combo.addItems(list(REASON_CATEGORIES))
        reason_box = QPlainTextEdit()
        reason_box.setPlaceholderText("Explain why this absence/tardy should be excused...")
        reason_box.setMinimumHeight(100)
        submit_btn = QPushButton("Submit to Professor")

        form.addRow("Date:", QLabel(str(record["attendance_date"])))
        form.addRow("Category:", cat_combo)
        form.addRow("Explanation:", reason_box)
        form.addRow(submit_btn)

        def on_submit():
            ok, msg = submit_excusal_request(
                record["log_id"], self.student_id, record["class_id"],
                cat_combo.currentText(), reason_box.toPlainText(),
            )
            if ok:
                QMessageBox.information(dlg, "Submitted", msg)
                dlg.accept()
                self.load_attendance()
            else:
                QMessageBox.warning(dlg, "Could Not Submit", msg)

        submit_btn.clicked.connect(on_submit)
        dlg.exec()

    def make_qr_badge(self):
        try:
            text = create_student_qr_data(self.student_id, self.student_name)
            self.qr_img = generate_qr_image(text)
            self.qr_pixmap = pil_image_to_qpixmap(self.qr_img)
            self.qr_label.setPixmap(self.qr_pixmap.scaled(156, 156, Qt.AspectRatioMode.KeepAspectRatio))
        except Exception as err:
            self.qr_label.setText(f"QR Error: {err}")

    def open_large_qr(self):
        if not self.qr_pixmap:
            return
        dlg = QDialog(self)
        dlg.setWindowTitle(f"QR Badge - {self.student_name}")
        layout = QVBoxLayout(dlg)
        layout.setContentsMargins(28, 28, 28, 28)

        # bright white frame so phone cameras read it cleanly even in dark mode
        white_box = QLabel()
        white_box.setAlignment(Qt.AlignmentFlag.AlignCenter)
        white_box.setStyleSheet("background-color: #ffffff; padding: 24px; border-radius: 12px;")
        white_box.setPixmap(self.qr_pixmap.scaled(460, 460, Qt.AspectRatioMode.KeepAspectRatio))

        close_btn = QPushButton("Close")
        close_btn.clicked.connect(dlg.accept)
        layout.addWidget(white_box, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(close_btn)
        dlg.exec()

    def save_qr(self):
        if not self.qr_img:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save QR Badge", f"qr_student_{self.student_id}.png", "PNG Files (*.png)")
        if path:
            self.qr_img.save(path)
            QMessageBox.information(self, "QR Saved", f"Saved QR badge to:\n{path}")
