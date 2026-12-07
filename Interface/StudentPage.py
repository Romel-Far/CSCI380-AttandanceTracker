from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from DatabaseConnection import get_attendance_stats, get_student_attendance
from QR.qr_generator import create_student_qr_data, generate_qr_image, pil_image_to_qpixmap


class StudentPage(QWidget):
    logout_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.student_id = 0
        self.student_name = ""
        self.qr_img = None
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(8)

        # top bar with welcome text and logout button
        top_row = QHBoxLayout()
        self.welcome = QLabel("Student Dashboard")
        self.welcome.setStyleSheet("font-size: 16px; font-weight: bold;")
        self.logout_btn = QPushButton("Log out")
        self.logout_btn.clicked.connect(self.logout_requested.emit)
        top_row.addWidget(self.welcome)
        top_row.addStretch()
        top_row.addWidget(self.logout_btn)
        layout.addLayout(top_row)

        # attendance summary and low-attendance warning
        self.stats_label = QLabel("Attendance Rate: --")
        self.stats_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        self.warning_label = QLabel("")
        self.warning_label.setStyleSheet("color: #c0392b; font-weight: bold;")
        layout.addWidget(self.stats_label)
        layout.addWidget(self.warning_label)

        # read-only attendance history table
        self.history_table = QTableWidget(0, 3)
        self.history_table.setHorizontalHeaderLabels(["Class", "Date", "Status"])
        self.history_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.history_table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.history_table, 2)

        # personal QR badge section
        qr_row = QHBoxLayout()
        self.qr_label = QLabel("QR Badge")
        self.qr_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.qr_label.setFixedSize(160, 160)
        self.save_btn = QPushButton("Save My QR Badge (PNG)")
        self.save_btn.clicked.connect(self.save_qr)
        qr_row.addWidget(self.qr_label)
        qr_row.addWidget(self.save_btn)
        qr_row.addStretch()
        layout.addLayout(qr_row)

    def load_student(self, student_id, student_name):
        self.student_id = student_id
        self.student_name = student_name
        self.welcome.setText(f"Student Dashboard - {student_name} (ID: {student_id})")
        self.load_attendance()
        self.make_qr_badge()

    def load_attendance(self):
        rows = get_student_attendance(self.student_id)
        stats = get_attendance_stats(rows)
        self.stats_label.setText(
            f"Overall Rate: {stats['rate_pct']}%  |  "
            f"Present: {stats['present']}  Tardy: {stats['tardy']}  "
            f"Absent: {stats['absent']}  Total: {stats['total']}"
        )
        if stats["low_flag"]:
            self.warning_label.setText("WARNING: Your attendance is below 75%!")
        else:
            self.warning_label.setText("")

        self.history_table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            self.history_table.setItem(r, 0, QTableWidgetItem(str(row["class_name"])))
            self.history_table.setItem(r, 1, QTableWidgetItem(str(row["attendance_date"])))
            self.history_table.setItem(r, 2, QTableWidgetItem(str(row["status"])))

    def make_qr_badge(self):
        try:
            text = create_student_qr_data(self.student_id, self.student_name)
            self.qr_img = generate_qr_image(text)
            pix = pil_image_to_qpixmap(self.qr_img)
            self.qr_label.setPixmap(pix.scaled(150, 150, Qt.AspectRatioMode.KeepAspectRatio))
        except Exception as err:
            self.qr_label.setText(f"QR Error: {err}")

    def save_qr(self):
        if not self.qr_img:
            return
        default_file = f"qr_student_{self.student_id}.png"
        path, _ = QFileDialog.getSaveFileName(self, "Save QR Badge", default_file, "PNG Files (*.png)")
        if not path:
            return
        self.qr_img.save(path)
        QMessageBox.information(self, "QR Saved", f"Saved QR badge to:\n{path}")
