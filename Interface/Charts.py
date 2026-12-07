from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import QWidget


class DonutChartWidget(QWidget):
    """Draws a simple attendance percentage ring."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.rate_pct = 100.0
        self.subtitle = "0 / 0 sessions"
        self.setMinimumSize(210, 210)

    def set_data(self, rate_pct, present_count, total_count):
        self.rate_pct = max(0.0, min(100.0, float(rate_pct)))
        self.subtitle = f"{present_count} / {total_count} attended"
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        size = min(self.width(), self.height()) - 32
        rect = QRectF((self.width() - size) / 2, (self.height() - size) / 2, size, size)

        # background ring
        bg_pen = QPen(QColor("#334155"), 16)
        bg_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(bg_pen)
        painter.drawArc(rect, 0, 360 * 16)

        # foreground progress arc
        color = QColor("#22c55e") if self.rate_pct >= 75.0 else QColor("#ef4444")
        fg_pen = QPen(color, 16)
        fg_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(fg_pen)
        span_angle = int(-360 * 16 * (self.rate_pct / 100.0))
        painter.drawArc(rect, 90 * 16, span_angle)

        # center percentage text
        painter.setPen(QColor("#f8fafc"))
        painter.setFont(QFont("Segoe UI", 22, QFont.Weight.Bold))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, f"{self.rate_pct:.1f}%")

        # subtitle under the percentage
        sub_rect = QRectF(rect.left(), rect.center().y() + 22, rect.width(), 24)
        painter.setPen(QColor("#94a3b8"))
        painter.setFont(QFont("Segoe UI", 10))
        painter.drawText(sub_rect, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, self.subtitle)


class ClassBarChartWidget(QWidget):
    """Draws horizontal attendance bars for each enrolled class."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.items = []
        self.setMinimumSize(340, 210)

    def set_data(self, class_rows):
        self.items = class_rows
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        if not self.items:
            painter.setPen(QColor("#94a3b8"))
            painter.setFont(QFont("Segoe UI", 11))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "No attendance records yet.")
            return

        row_h = min(42, max(28, (self.height() - 16) // len(self.items)))
        bar_left = 175
        bar_max_w = max(80, self.width() - bar_left - 65)

        for idx, item in enumerate(self.items):
            y = 10 + idx * row_h
            # class name label
            painter.setPen(QColor("#e2e8f0"))
            painter.setFont(QFont("Segoe UI", 10, QFont.Weight.DemiBold))
            label_rect = QRectF(8, y, bar_left - 16, row_h - 8)
            painter.drawText(label_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, item["label"])

            # bar track
            track_rect = QRectF(bar_left, y + 8, bar_max_w, row_h - 20)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#334155"))
            painter.drawRoundedRect(track_rect, 6, 6)

            # filled bar
            pct = max(0.0, min(100.0, float(item["rate_pct"])))
            fill_color = QColor("#22c55e") if pct >= 75.0 else QColor("#ef4444")
            fill_rect = QRectF(bar_left, y + 8, bar_max_w * (pct / 100.0), row_h - 20)
            painter.setBrush(fill_color)
            painter.drawRoundedRect(fill_rect, 6, 6)

            # percentage text on the right
            painter.setPen(QColor("#cbd5e1"))
            pct_rect = QRectF(bar_left + bar_max_w + 8, y, 52, row_h - 8)
            painter.drawText(pct_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, f"{pct:.0f}%")
