from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QGridLayout,
    QLabel, QLineEdit, QPushButton, QMessageBox
)
from PyQt6.QtCore import Qt

class LoginDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.current_user = None
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("商品管理软件 - 登录")
        self.setFixedSize(400, 260)
        self.setModal(True)

        layout = QVBoxLayout()
        layout.setSpacing(20)

        title = QLabel("商品管理软件")
        title.setStyleSheet("font-size: 22px; font-weight: bold; color: #2c3e50;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(10)

        user_lbl = QLabel("用户名:")
        user_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        user_lbl.setFixedWidth(70)
        self.user_input = QLineEdit()
        self.user_input.setPlaceholderText("请输入用户名")
        grid.addWidget(user_lbl, 0, 0)
        grid.addWidget(self.user_input, 0, 1)

        pwd_lbl = QLabel("密码:")
        pwd_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        pwd_lbl.setFixedWidth(70)
        self.pwd_input = QLineEdit()
        self.pwd_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.pwd_input.setPlaceholderText("请输入密码")
        grid.addWidget(pwd_lbl, 1, 0)
        grid.addWidget(self.pwd_input, 1, 1)

        layout.addLayout(grid)

        self.login_btn = QPushButton("登录")
        self.login_btn.setFixedHeight(38)
        self.login_btn.clicked.connect(self.do_login)
        layout.addWidget(self.login_btn)

        # 管理员: admin / admin123 | 操作员: operator / op123456"
        hint = QLabel("管理员: admin / *** | 操作员: operator / ***")
        hint.setStyleSheet("color: #7f8c8d; font-size: 11px;")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(hint)

        self.setLayout(layout)

    def do_login(self):
        try:
            from models.database import get_users
            username = self.user_input.text().strip()
            password = self.pwd_input.text()
            for u in get_users():
                if u["username"] == username and u["password"] == password:
                    self.current_user = u
                    self.accept()
                    return
            QMessageBox.warning(self, "登录失败", "用户名或密码错误")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"登录时出错:\n{e}")

    def get_user(self):
        return self.current_user