"""集中管理全局 QSS,所有窗口复用同一份商业化样式。

设计目标:
- 纯白底 + 1px 浅灰边,克制清爽
- 企业深蓝(#1e40af)做主色,中性灰做辅色
- 按钮/输入/表格/工具栏/状态栏统一
- 字号、间距、圆角一致

注意:个别控件的 setProperty / 局部 setStyleSheet 会覆盖这里的规则(预期内),
    例如操作列的"修改/删除"按钮、详情列的橙色等带语义的样式由各页面自己设。
"""
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QGuiApplication


# ============== 配色 ==============
C_BG          = "#ffffff"
C_BG_SUBTLE   = "#f8fafc"   # 工具栏/表头/状态栏
C_BG_HOVER    = "#f1f5f9"   # 行/按钮 hover
C_BG_SELECTED = "#dbeafe"   # 选中行/选中 tab
C_BORDER      = "#e5e7eb"   # 1px 浅边
C_BORDER_STR  = "#d1d5db"   # 输入框边
C_TEXT        = "#1f2937"   # 主文字
C_TEXT_SUB    = "#6b7280"   # 副文字
C_TEXT_MUTED  = "#9ca3af"   # 弱化文字/hint
C_PRIMARY     = "#1e40af"   # 主色(企业深蓝)
C_PRIMARY_HV  = "#1d4ed8"   # hover
C_PRIMARY_AC  = "#1e3a8a"   # 按下/选中文字
C_PRIMARY_BG  = "#eff6ff"   # 主色淡背景(focus ring / pressed)
C_DANGER      = "#dc2626"
C_SUCCESS     = "#16a34a"
C_WARNING     = "#ea580c"


# ============== 全局 QSS ==============
# 注释里点出每个 selector 的意图,方便后续微调。
APP_QSS = f"""
/* ---------- 全局 ---------- */
QWidget {{
    background: {C_BG};
    color: {C_TEXT};
    font-family: "Microsoft YaHei", "Segoe UI", "Helvetica Neue", Arial, sans-serif;
    font-size: 13px;
}}

QMainWindow, QDialog {{
    background: {C_BG};
}}

/* ---------- 文本 ---------- */
QLabel {{
    background: transparent;
    color: {C_TEXT};
}}
QLabel[role="muted"] {{
    color: {C_TEXT_SUB};
}}

/* ---------- 按钮 ---------- */
QPushButton {{
    background: {C_BG};
    color: {C_TEXT};
    border: 1px solid {C_BORDER_STR};
    border-radius: 4px;
    padding: 5px 14px;
    min-height: 22px;
}}
QPushButton:hover {{
    border-color: {C_PRIMARY};
    color: {C_PRIMARY};
}}
QPushButton:pressed {{
    background: {C_PRIMARY_BG};
    color: {C_PRIMARY_AC};
    border-color: {C_PRIMARY};
}}
QPushButton:disabled {{
    background: {C_BG_SUBTLE};
    color: {C_TEXT_MUTED};
    border-color: {C_BORDER};
}}

/* 主操作按钮:加 objectName="primary" 后自动套用蓝色填充样式 */
QPushButton#primary {{
    background: {C_PRIMARY};
    color: white;
    border: 1px solid {C_PRIMARY};
    font-weight: 600;
}}
QPushButton#primary:hover {{
    background: {C_PRIMARY_HV};
    border-color: {C_PRIMARY_HV};
    color: white;
}}
QPushButton#primary:pressed {{
    background: {C_PRIMARY_AC};
    border-color: {C_PRIMARY_AC};
    color: white;
}}
QPushButton#primary:disabled {{
    background: {C_BORDER};
    color: {C_TEXT_MUTED};
    border-color: {C_BORDER};
}}

/* ---------- 输入控件 ---------- */
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QDateEdit, QTextEdit {{
    background: {C_BG};
    color: {C_TEXT};
    border: 1px solid {C_BORDER_STR};
    border-radius: 4px;
    padding: 4px 8px;
    selection-background-color: {C_PRIMARY_BG};
    selection-color: {C_PRIMARY_AC};
}}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus,
QComboBox:focus, QDateEdit:focus, QTextEdit:focus {{
    border-color: {C_PRIMARY};
}}

QLineEdit:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled,
QComboBox:disabled, QDateEdit:disabled, QTextEdit:disabled {{
    background: {C_BG_SUBTLE};
    color: {C_TEXT_MUTED};
    border-color: {C_BORDER};
}}

QComboBox::drop-down {{
    border: none;
    width: 18px;
}}
QComboBox QAbstractItemView {{
    border: 1px solid {C_BORDER_STR};
    background: {C_BG};
    selection-background-color: {C_PRIMARY_BG};
    selection-color: {C_PRIMARY_AC};
    outline: 0;
}}

/* ---------- 表格 ---------- */
QTableWidget, QTableView {{
    background: {C_BG};
    alternate-background-color: {C_BG_SUBTLE};
    border: 1px solid {C_BORDER};
    gridline-color: {C_BORDER};
    selection-background-color: {C_BG_SELECTED};
    selection-color: {C_PRIMARY_AC};
    outline: 0;
}}
QTableWidget::item, QTableView::item {{
    padding: 4px 6px;
    border: none;
}}
QTableWidget::item:selected, QTableView::item:selected {{
    background: {C_BG_SELECTED};
    color: {C_PRIMARY_AC};
}}

QHeaderView::section {{
    background: {C_BG_SUBTLE};
    color: {C_TEXT};
    padding: 7px 8px;
    border: none;
    border-right: 1px solid {C_BORDER};
    border-bottom: 1px solid {C_BORDER};
    font-weight: 600;
}}
QHeaderView::section:hover {{
    background: {C_BG_HOVER};
}}

/* ---------- Tabs ---------- */
QTabWidget::pane {{
    background: {C_BG};
    border: 1px solid {C_BORDER};
    border-top: none;
    top: -1px;
}}
QTabBar {{
    background: {C_BG};
    border: none;
}}
QTabBar::tab {{
    background: {C_BG_SUBTLE};
    color: {C_TEXT_SUB};
    padding: 9px 18px;
    border: 1px solid {C_BORDER};
    border-bottom: none;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
    margin-right: 2px;
}}
QTabBar::tab:hover:!selected {{
    background: {C_BG_HOVER};
    color: {C_PRIMARY};
}}
QTabBar::tab:selected {{
    background: {C_BG};
    color: {C_PRIMARY};
    border-bottom: 2px solid {C_PRIMARY};
    font-weight: 600;
}}

/* ---------- 工具栏 ---------- */
QToolBar {{
    background: {C_BG};
    border-bottom: 1px solid {C_BORDER};
    spacing: 6px;
    padding: 6px 10px;
}}
QToolBar::separator {{
    background: {C_BORDER};
    width: 1px;
    margin: 4px 6px;
}}

/* ---------- 状态栏 ---------- */
QStatusBar {{
    background: {C_BG_SUBTLE};
    color: {C_TEXT_SUB};
    border-top: 1px solid {C_BORDER};
}}
QStatusBar::item {{
    border: none;
}}

/* ---------- 菜单 ---------- */
QMenu {{
    background: {C_BG};
    border: 1px solid {C_BORDER_STR};
    padding: 4px 0;
}}
QMenu::item {{
    padding: 6px 22px 6px 18px;
}}
QMenu::item:selected {{
    background: {C_PRIMARY_BG};
    color: {C_PRIMARY_AC};
}}
QMenu::separator {{
    height: 1px;
    background: {C_BORDER};
    margin: 4px 8px;
}}

/* ---------- 滚动条 ---------- */
QScrollBar:vertical {{
    background: {C_BG};
    width: 10px;
    border: none;
}}
QScrollBar::handle:vertical {{
    background: #cbd5e1;
    border-radius: 4px;
    min-height: 24px;
    margin: 2px;
}}
QScrollBar::handle:vertical:hover {{
    background: #94a3b8;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
    background: none;
    border: none;
}}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: none;
}}

QScrollBar:horizontal {{
    background: {C_BG};
    height: 10px;
    border: none;
}}
QScrollBar::handle:horizontal {{
    background: #cbd5e1;
    border-radius: 4px;
    min-width: 24px;
    margin: 2px;
}}
QScrollBar::handle:horizontal:hover {{
    background: #94a3b8;
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    height: 0;
    width: 0;
    background: none;
    border: none;
}}

/* ---------- 复选框 ---------- */
QCheckBox {{
    spacing: 6px;
    background: transparent;
}}
QCheckBox::indicator {{
    width: 14px;
    height: 14px;
    border: 1px solid {C_BORDER_STR};
    border-radius: 3px;
    background: {C_BG};
}}
QCheckBox::indicator:hover {{
    border-color: {C_PRIMARY};
}}
QCheckBox::indicator:checked {{
    background: {C_PRIMARY};
    border-color: {C_PRIMARY};
    image: none;
}}

/* ---------- Tooltip ---------- */
QToolTip {{
    background: {C_TEXT};
    color: white;
    border: none;
    padding: 4px 8px;
    border-radius: 3px;
}}

/* ---------- 信息提示(状态文字) ---------- */
QStatusBar QLabel {{
    color: {C_TEXT_SUB};
}}
"""


def apply_app_style(app: QApplication) -> None:
    """在 QApplication 上套 Fusion 风格 + 全局 QSS,所有窗口都生效。"""
    app.setStyle("Fusion")
    app.setStyleSheet(APP_QSS)


def primary_button(button) -> None:
    """把按钮标记为 primary,会套用主色填充样式。
    用法:self.ok_btn = QPushButton("确定"); primary_button(self.ok_btn)
    """
    button.setObjectName("primary")
    button.setCursor(__import__("PyQt6.QtCore", fromlist=["Qt"]).Qt.CursorShape.PointingHandCursor)


def center_on_screen(widget, width: int, height: int) -> None:
    """把 widget 居中显示在主屏幕可用区域。

    规则:
    - 水平永远居中。
    - 垂直:高度 <= 屏幕可用高度时居中;超出时靠顶部对齐(y=0),
      保证大屏上弹窗顶部始终可见,不会被任务栏/屏幕边缘遮挡。

    用 availableGeometry 而非 screenGeometry,避开任务栏区域。
    """
    screen_geo = QGuiApplication.primaryScreen().availableGeometry()
    x = screen_geo.x() + (screen_geo.width() - width) // 2
    if height <= screen_geo.height():
        y = screen_geo.y() + (screen_geo.height() - height) // 2
    else:
        y = screen_geo.y()
    widget.setGeometry(x, y, width, height)


def install_center_on_show(widget, width: int, height: int) -> None:
    """安装 showEvent 钩子:每次显示时强制居中。

    为什么需要这个:QDialog 在 showEvent 阶段会被 Qt 窗口管理器
    (特别是 Windows)重新定位,导致 init_ui 里 setGeometry 设置的
    居中位置被覆盖。必须在 showEvent 里再次设置才能保证最终位置正确。

    钩子只在 widget 自己的 showEvent 上加,不修改类继承,实例独立。
    """
    original = widget.showEvent

    def _wrapped(event):
        # 先让原 showEvent 跑(让 Qt 完成窗口管理器的定位),
        # 然后用 move() 校正位置(只改位置不改尺寸,不影响 layout)。
        try:
            original(event)
        finally:
            screen_geo = QGuiApplication.primaryScreen().availableGeometry()
            x = screen_geo.x() + (screen_geo.width() - width) // 2
            if height <= screen_geo.height():
                y = screen_geo.y() + (screen_geo.height() - height) // 2
            else:
                y = screen_geo.y()
            widget.move(x, y)

    widget.showEvent = _wrapped
