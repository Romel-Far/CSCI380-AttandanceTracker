# Modern dark slate theme for fullscreen/maximized desktop use

DARK_THEME_QSS = """
QMainWindow, QWidget, QDialog {
    background-color: #0f172a;
    color: #e2e8f0;
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 14px;
}

QLabel#TitleLabel {
    font-size: 24px;
    font-weight: bold;
    color: #f8fafc;
}

QLabel#SectionLabel {
    font-size: 16px;
    font-weight: bold;
    color: #cbd5e1;
}

QLabel#WarningLabel {
    color: #f87171;
    font-weight: bold;
    font-size: 14px;
}

QFrame#CardFrame, QGroupBox {
    background-color: #1e293b;
    border: 1px solid #334155;
    border-radius: 10px;
    padding: 12px;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #94a3b8;
    font-weight: bold;
}

QLineEdit, QComboBox, QSpinBox, QDateEdit, QPlainTextEdit {
    background-color: #1e293b;
    color: #f1f5f9;
    border: 1px solid #475569;
    border-radius: 6px;
    padding: 7px 10px;
    min-height: 22px;
}

QLineEdit:focus, QComboBox:focus, QPlainTextEdit:focus {
    border: 1px solid #38bdf8;
}

QPushButton {
    background-color: #2563eb;
    color: #ffffff;
    border: none;
    border-radius: 6px;
    padding: 8px 16px;
    font-weight: 600;
    min-height: 24px;
}

QPushButton:hover {
    background-color: #3b82f6;
}

QPushButton:disabled {
    background-color: #334155;
    color: #64748b;
}

QPushButton#SecondaryBtn {
    background-color: #334155;
    color: #e2e8f0;
}

QPushButton#SecondaryBtn:hover {
    background-color: #475569;
}

QPushButton#DangerBtn {
    background-color: #dc2626;
}

QPushButton#DangerBtn:hover {
    background-color: #ef4444;
}

QPushButton#SuccessBtn {
    background-color: #16a34a;
}

QPushButton#SuccessBtn:hover {
    background-color: #22c55e;
}

QTableWidget {
    background-color: #1e293b;
    alternate-background-color: #162032;
    color: #e2e8f0;
    gridline-color: #334155;
    border: 1px solid #334155;
    border-radius: 8px;
    selection-background-color: #1d4ed8;
}

QHeaderView::section {
    background-color: #0f172a;
    color: #94a3b8;
    font-weight: bold;
    padding: 8px;
    border: none;
    border-bottom: 1px solid #334155;
}

QTabWidget::pane {
    border: 1px solid #334155;
    border-radius: 8px;
    background-color: #0f172a;
}

QTabBar::tab {
    background-color: #1e293b;
    color: #94a3b8;
    padding: 10px 20px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    margin-right: 4px;
    font-weight: 600;
}

QTabBar::tab:selected {
    background-color: #2563eb;
    color: #ffffff;
}
"""
