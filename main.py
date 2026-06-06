import sys
import os
import qdarkstyle
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QIcon
from PyQt6.QtCore import Qt

def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(qdarkstyle.load_stylesheet(qdarkstyle.LightPalette))

    # 应用图标
    icon_path = os.path.join('./', "resources", "icons", "app_icon.png")
    print(icon_path)
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    from models.database import init_database
    init_database()

    from ui.login_dialog import LoginDialog
    login = LoginDialog()
    if login.exec() != 1:
        sys.exit(0)

    user = login.get_user()
    from ui.main_window import MainWindow
    main_win = MainWindow(user, user["role"] == "admin")
    main_win.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()