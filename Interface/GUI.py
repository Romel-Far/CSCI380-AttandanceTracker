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
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from DatabaseConnection import check_credentials, get_all_demo_accounts
from ProfessorPage import ProfessorPage
from RegistrarPage import RegistrarPage
from StudentPage import StudentPage
from Theme import DARK_THEME_QSS


class RolePage(QWidget):
    role_selected = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        root = QVBoxLayout(self)
        root.setAlignment(Qt.AlignmentFlag.AlignCenter)

        card = QFrame()
        card.setObjectName("CardFrame")
        card.setFixedWidth(440)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(32, 32, 32, 32)
        layout.setSpacing(14)

        title = QLabel("CSCI 380 Attendance Tracker")
        title.setObjectName("TitleLabel")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle = QLabel("Select your account type to sign in")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(8)

        for role in ("Student", "Professor", "Admin"):
            btn = QPushButton(role)
            btn.setMinimumHeight(46)
            btn.clicked.connect(lambda _, r=role: self.role_selected.emit(r))
            layout.addWidget(btn)
        root.addWidget(card)


class LoginPage(QWidget):
    back_requested = pyqtSignal()
    login_succeeded = pyqtSignal(dict)

    def __init__(self):
        super().__init__()
        self.role = ""
        self.setup_ui()

    def setup_ui(self):
        split = QHBoxLayout(self)
        split.setContentsMargins(40, 30, 40, 30)
        split.setSpacing(28)

        # left: login form card
        left_wrap = QVBoxLayout()
        left_wrap.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card = QFrame()
        card.setObjectName("CardFrame")
        card.setFixedWidth(440)
        form_box = QVBoxLayout(card)
        form_box.setContentsMargins(28, 28, 28, 28)
        form_box.setSpacing(12)

        self.title = QLabel("Login")
        self.title.setObjectName("TitleLabel")
        self.title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.username_input = QLineEdit()
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)

        form = QFormLayout()
        form.addRow("Email / Name:", self.username_input)
        form.addRow("Password:", self.password_input)

        self.message = QLabel("")
        self.message.setObjectName("WarningLabel")
        self.message.setAlignment(Qt.AlignmentFlag.AlignCenter)

        back_btn = QPushButton("Back")
        back_btn.setObjectName("SecondaryBtn")
        login_btn = QPushButton("Log in")
        login_btn.setDefault(True)
        btns = QHBoxLayout()
        btns.addWidget(back_btn)
        btns.addWidget(login_btn)

        form_box.addWidget(self.title)
        form_box.addLayout(form)
        form_box.addWidget(self.message)
        form_box.addLayout(btns)
        left_wrap.addWidget(card)
        split.addLayout(left_wrap, 1)

        # right: scrollable demo credentials cheat sheet
        cheat_card = QFrame()
        cheat_card.setObjectName("CardFrame")
        cheat_layout = QVBoxLayout(cheat_card)
        cheat_layout.setContentsMargins(16, 16, 16, 16)
        cheat_title = QLabel("Demo Login Cheat Sheet")
        cheat_title.setObjectName("SectionLabel")
        cheat_layout.addWidget(cheat_title)

        self.cheat_scroll = QScrollArea()
        self.cheat_scroll.setWidgetResizable(True)
        self.cheat_container = QWidget()
        self.cheat_list_layout = QVBoxLayout(self.cheat_container)
        self.cheat_list_layout.setSpacing(8)
        self.cheat_scroll.setWidget(self.cheat_container)
        cheat_layout.addWidget(self.cheat_scroll)
        split.addWidget(cheat_card, 1)

        back_btn.clicked.connect(self.back_requested.emit)
        login_btn.clicked.connect(self.attempt_login)
        self.username_input.returnPressed.connect(self.password_input.setFocus)
        self.password_input.returnPressed.connect(self.attempt_login)

    def set_role(self, role):
        self.role = role
        self.title.setText(f"{role} Login")
        self.username_input.clear()
        self.password_input.clear()
        self.message.clear()
        self.load_cheat_sheet()
        self.username_input.setFocus()

    def load_cheat_sheet(self):
        while self.cheat_list_layout.count():
            item = self.cheat_list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        accounts = [a for a in get_all_demo_accounts() if a["role"] == self.role]
        for acc in accounts:
            row = QFrame()
            row.setStyleSheet("background-color: #0f172a; border-radius: 6px; padding: 6px;")
            rl = QHBoxLayout(row)
            info = QLabel(f"<b>{acc['name']}</b><br>{acc['login']}  |  {acc['password']}")
            copy_btn = QPushButton("Copy")
            copy_btn.setObjectName("SecondaryBtn")
            copy_btn.clicked.connect(lambda _, u=acc["login"], p=acc["password"]: self.copy_creds(u, p))
            fill_btn = QPushButton("Fill Login")
            fill_btn.clicked.connect(lambda _, u=acc["login"], p=acc["password"]: self.fill_creds(u, p))
            rl.addWidget(info, 1)
            rl.addWidget(copy_btn)
            rl.addWidget(fill_btn)
            self.cheat_list_layout.addWidget(row)
        self.cheat_list_layout.addStretch()

    def copy_creds(self, username, password):
        QApplication.clipboard().setText(f"{username}\n{password}")
        self.message.setText(f"Copied {username} credentials to clipboard.")

    def fill_creds(self, username, password):
        self.username_input.setText(username)
        self.password_input.setText(password)
        self.message.setText("Filled! Click Log in.")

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
        self.setWindowTitle("CSCI 380 Attendance Tracker")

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
        self.stack.setCurrentWidget(self.role_page)

    def show_login(self, role):
        self.login_page.set_role(role)
        self.stack.setCurrentWidget(self.login_page)

    def show_dashboard(self, user):
        role = user["role"]
        if role == "Student":
            self.student_page.load_student(user["user_id"], user["name"])
            self.stack.setCurrentWidget(self.student_page)
        elif role == "Professor":
            self.professor_page.load_professor(user["user_id"], user["name"])
            self.stack.setCurrentWidget(self.professor_page)
        elif role == "Admin":
            self.registrar_page.load_dashboard(user["name"])
            self.stack.setCurrentWidget(self.registrar_page)

    def closeEvent(self, event):
        self.professor_page.stop_camera()
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyleSheet(DARK_THEME_QSS)
    window = MainWindow()
    window.showMaximized()
    sys.exit(app.exec())
