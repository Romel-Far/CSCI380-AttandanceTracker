import os
import sys

# add project root and Interface folder so imports work from anywhere
root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
interface_dir = os.path.dirname(__file__)
for path in (root_dir, interface_dir):
    if path not in sys.path:
        sys.path.insert(0, path)

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QApplication,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from DatabaseConnection import check_credentials
from ProfessorPage import ProfessorPage
from RegistrarPage import RegistrarPage
from StudentPage import StudentPage


class RolePage(QWidget):
    role_selected = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        title = QLabel("Please select account")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 20px; font-weight: bold;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(60, 40, 60, 40)
        layout.setSpacing(12)
        layout.addStretch()
        layout.addWidget(title)
        layout.addSpacing(16)

        for role in ("Student", "Professor", "Admin"):
            button = QPushButton(role)
            button.setMinimumHeight(40)
            button.clicked.connect(lambda _, r=role: self.role_selected.emit(r))
            layout.addWidget(button)
        layout.addStretch()


class LoginPage(QWidget):
    back_requested = pyqtSignal()
    login_succeeded = pyqtSignal(dict)

    def __init__(self):
        super().__init__()
        self.role = ""
        self.title = QLabel()
        self.title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title.setStyleSheet("font-size: 20px; font-weight: bold;")

        self.username_input = QLineEdit()
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        form = QFormLayout()
        form.addRow("Email / Username:", self.username_input)
        form.addRow("Password:", self.password_input)

        self.message = QLabel("")
        self.message.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.message.setStyleSheet("color: #c0392b;")

        back_button = QPushButton("Back")
        login_button = QPushButton("Log in")
        login_button.setDefault(True)
        buttons = QHBoxLayout()
        buttons.addWidget(back_button)
        buttons.addWidget(login_button)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(60, 40, 60, 40)
        layout.setSpacing(12)
        layout.addStretch()
        layout.addWidget(self.title)
        layout.addSpacing(16)
        layout.addLayout(form)
        layout.addWidget(self.message)
        layout.addLayout(buttons)
        layout.addStretch()

        back_button.clicked.connect(self.back_requested.emit)
        login_button.clicked.connect(self.attempt_login)
        self.username_input.returnPressed.connect(self.password_input.setFocus)
        self.password_input.returnPressed.connect(self.attempt_login)

    def set_role(self, role):
        self.role = role
        self.title.setText(f"{role} Login")
        self.username_input.clear()
        self.password_input.clear()
        self.message.clear()
        self.username_input.setFocus()

    def attempt_login(self):
        username = self.username_input.text().strip()
        password = self.password_input.text()
        if not username or not password:
            self.message.setText("Enter your username and password.")
            return
        user = check_credentials(username, password, self.role)
        if user:
            self.login_succeeded.emit(user)
            return
        self.message.setText("Incorrect username or password.")
        self.password_input.clear()
        self.password_input.setFocus()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Attendance Tracker")
        self.resize(440, 360)

        self.role_page = RolePage()
        self.login_page = LoginPage()
        self.student_page = StudentPage()
        self.professor_page = ProfessorPage()
        self.registrar_page = RegistrarPage()

        self.stack = QStackedWidget()
        for page in (self.role_page, self.login_page, self.student_page, self.professor_page, self.registrar_page):
            self.stack.addWidget(page)
        self.setCentralWidget(self.stack)

        self.role_page.role_selected.connect(self.show_login)
        self.login_page.back_requested.connect(self.show_roles)
        self.login_page.login_succeeded.connect(self.show_dashboard)
        self.student_page.logout_requested.connect(self.show_roles)
        self.professor_page.logout_requested.connect(self.show_roles)
        self.registrar_page.logout_button.clicked.connect(self.show_roles)

    def show_roles(self):
        self.resize(440, 360)
        self.stack.setCurrentWidget(self.role_page)

    def show_login(self, role):
        self.resize(440, 360)
        self.login_page.set_role(role)
        self.stack.setCurrentWidget(self.login_page)

    def show_dashboard(self, user):
        # route each role to its own dashboard
        role = user["role"]
        if role == "Student":
            self.resize(620, 520)
            self.student_page.load_student(user["user_id"], user["name"])
            self.stack.setCurrentWidget(self.student_page)
        elif role == "Professor":
            self.resize(840, 540)
            self.professor_page.load_professor(user["user_id"], user["name"])
            self.stack.setCurrentWidget(self.professor_page)
        elif role == "Admin":
            self.resize(840, 600)
            self.registrar_page.load_dashboard(user["name"])
            self.stack.setCurrentWidget(self.registrar_page)

    def closeEvent(self, event):
        self.professor_page.stop_camera()
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
