from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QLineEdit, QPushButton, QMessageBox, QFrame
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QPixmap
import os

from ui.style import primary_button


class PasswordLineEdit(QLineEdit):
    """
    密码输入框,用 * 作为掩码字符(默认是 ●)。

    实现思路:paintEvent 时把 echoMode 临时切到 Normal、把 text 临时替换为
    同长度的 '*',由父类 QLineEdit 完成实际绘制,然后立即还原。这样:
    - 输入、剪贴板、撤销、光标位置、IME 等行为完全跟标准 Password 模式一致;
    - 视觉上看到的全是 *。
    - 不依赖 PyQt6 是否暴露 setPasswordCharacter,兼容性最好。
    """
    def paintEvent(self, event):
        if self.echoMode() != QLineEdit.EchoMode.Password or not self.text():
            super().paintEvent(event)
            return

        real_text = self.text()
        cursor_pos = self.cursorPosition()
        sel_start = self.selectionStart()
        sel_length = self.selectionLength()

        self.blockSignals(True)
        try:
            self.setEchoMode(QLineEdit.EchoMode.Normal)
            self.setText("*" * len(real_text))
            self.setCursorPosition(cursor_pos)
            if sel_length > 0:
                self.setSelection(sel_start, sel_length)
            super().paintEvent(event)
        finally:
            self.setEchoMode(QLineEdit.EchoMode.Password)
            self.setText(real_text)
            self.setCursorPosition(cursor_pos)
            if sel_length > 0:
                self.setSelection(sel_start, sel_length)
            self.blockSignals(False)


class LoginDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.current_user = None
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("商品管理系统 - 登录")
        self.setFixedSize(440, 480)
        self.setModal(True)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # ── 顶部品牌区:深蓝底 + 标题 + 副标题 ──
        brand = QFrame()
        brand.setStyleSheet(
            "QFrame { background: #1e40af; border: none; }"
            "QLabel { color: white; background: transparent; }"
        )
        brand_layout = QVBoxLayout(brand)
        brand_layout.setContentsMargins(0, 32, 0, 28)
        brand_layout.setSpacing(8)

        # logo（资源里有的就显示，没有就跳过）
        logo_lbl = QLabel()
        logo_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "resources", "icons", "logo.png"
        )
        if os.path.exists(logo_path):
            pix = QPixmap(logo_path).scaled(
                56, 56,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            logo_lbl.setPixmap(pix)
        else:
            logo_lbl.setText("◆")
            logo_lbl.setStyleSheet("color: white; font-size: 32px; background: transparent;")
        brand_layout.addWidget(logo_lbl)

        title = QLabel("商品管理系统")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: white; font-size: 22px; font-weight: 600; background: transparent;")
        brand_layout.addWidget(title)

        subtitle = QLabel("Product Management System")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("color: rgba(255,255,255,0.7); font-size: 12px; background: transparent;")
        brand_layout.addWidget(subtitle)

        outer.addWidget(brand)

        # ── 表单区 ──
        form = QVBoxLayout()
        form.setContentsMargins(40, 32, 40, 24)
        form.setSpacing(14)

        user_lbl = QLabel("账号")
        user_lbl.setStyleSheet("color: #6b7280; font-size: 12px;")
        form.addWidget(user_lbl)
        self.user_input = QLineEdit()
        self.user_input.setPlaceholderText("请输入用户名")
        self.user_input.setFixedHeight(38)
        form.addWidget(self.user_input)

        form.addSpacing(4)
        pwd_lbl = QLabel("密码")
        pwd_lbl.setStyleSheet("color: #6b7280; font-size: 12px;")
        form.addWidget(pwd_lbl)
        self.pwd_input = PasswordLineEdit()
        self.pwd_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.pwd_input.setPlaceholderText("请输入密码")
        self.pwd_input.setFixedHeight(38)
        self.pwd_input.returnPressed.connect(self.do_login)
        form.addWidget(self.pwd_input)

        form.addSpacing(8)
        self.login_btn = QPushButton("登 录")
        self.login_btn.setFixedHeight(40)
        self.login_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.login_btn.clicked.connect(self.do_login)
        primary_button(self.login_btn)
        form.addWidget(self.login_btn)

        outer.addLayout(form)

        # ── 底部提示 ──
        hint = QLabel("管理员 admin / ******    ·    操作员 operator / ******")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setStyleSheet("color: #9ca3af; font-size: 11px; padding: 12px 0 16px 0;")
        outer.addWidget(hint)

        # 默认焦点
        self.user_input.setFocus()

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
