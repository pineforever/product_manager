from PyQt6.QtWidgets import (
    QMainWindow, QTabWidget, QToolBar, QStatusBar,
    QMessageBox, QLabel
)
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QAction, QGuiApplication

from ui.product_table import ProductTable
from ui.categories import CATEGORIES
from ui.query_window import TransactionQueryWindow


class MainWindow(QMainWindow):
    def __init__(self, current_user, is_admin):
        super().__init__()
        self.current_user = current_user
        self.is_admin = is_admin
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("商品管理系统  ·  瓦片 / 地板砖 进销存管理")
        # 水平居中 + 垂直靠上,高度收一点避免 768 屏底部被任务栏遮挡
        screen_geo = QGuiApplication.primaryScreen().availableGeometry()
        win_w, win_h = 1280, 720
        x = (screen_geo.width() - win_w) // 2
        self.setGeometry(x, 0, win_w, win_h)
        self.setMinimumSize(1100, 600)

        # 工具栏
        toolbar = QToolBar()
        toolbar.setIconSize(QSize(20, 20))
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        role_text = "管理员" if self.is_admin else "操作员"
        perm_text = "所有权限" if self.is_admin else "仅买卖"
        self.user_label = QLabel(f"{role_text}: {self.current_user['username']}  |  {perm_text}")
        toolbar.addWidget(self.user_label)
        toolbar.addSeparator()

        if self.is_admin:
            refresh_act = QAction("刷新", self)
            refresh_act.triggered.connect(self.refresh_all)
            toolbar.addAction(refresh_act)

        # 查询记录:所有角色都可用(全局流水查询 + 表格打印 + 导出)
        query_act = QAction("查询记录", self)
        query_act.triggered.connect(self.open_transaction_query)
        toolbar.addAction(query_act)

        logout_act = QAction("退出登录", self)
        logout_act.triggered.connect(self.logout)
        toolbar.addAction(logout_act)

        # Tab 页
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.product_tabs = {}
        for cat in CATEGORIES:
            tab = ProductTable(cat, self.is_admin, self.current_user)
            self.product_tabs[cat] = tab
            self.tabs.addTab(tab, cat)

        self.setCentralWidget(self.tabs)

        # 状态栏
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪")

    def refresh_all(self):
        for tab in self.product_tabs.values():
            tab.load_data()
        self.status_bar.showMessage("已刷新", 3000)

    def open_transaction_query(self):
        from ui.query_window import TransactionQueryWindow
        dlg = TransactionQueryWindow(self)
        dlg.exec()

    def logout(self):
        reply = QMessageBox.question(self, "退出", "确定退出登录？",
                                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            self.hide()
            from ui.login_dialog import LoginDialog
            login = LoginDialog()
            if login.exec() != login.DialogCode.Accepted:
                self.close()
                return
            self.current_user = login.get_user()
            self.is_admin = self.current_user["role"] == "admin"
            self._rebuild_tabs()
            self.show()

    def _rebuild_tabs(self):
        role_text = "管理员" if self.is_admin else "操作员"
        perm_text = "所有权限" if self.is_admin else "仅买卖"
        self.user_label.setText(f"{role_text}: {self.current_user['username']}  |  {perm_text}")
        self.tabs.clear()
        self.product_tabs.clear()
        for cat in CATEGORIES:
            tab = ProductTable(cat, self.is_admin, self.current_user)
            self.product_tabs[cat] = tab
            self.tabs.addTab(tab, cat)