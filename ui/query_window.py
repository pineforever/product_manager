import os
import sys
import datetime

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QFrame,
    QLabel, QLineEdit, QComboBox, QPushButton, QToolButton,
    QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QCheckBox, QWidget, QCalendarWidget
)
from PyQt6.QtCore import Qt, QDate, QSize, QSizeF, pyqtSignal, QPointF, QRectF, QLineF
from PyQt6.QtGui import (
    QFont, QPixmap, QFontMetrics, QPainter,
    QTextDocument, QTextCursor, QTextBlockFormat, QTextCharFormat,
    QTextTableFormat, QTextLength, QTextTableCellFormat, QColor, QBrush,
    QTextFrameFormat,
)
from PyQt6.QtPrintSupport import QPrinter, QPrintDialog

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font as ExcelFont
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False

from ui.style import primary_button, center_on_screen, install_center_on_show


class DateLineEdit(QWidget):
    """日期输入:QLabel 显示 yyyy-MM-dd + 右侧按钮弹日历。

    QDateEdit 在某些环境下会把数字渲染成点;
    QLineEdit 在宽度不够时会把文字 elide 成 "..."(三个点)。
    改用 QLabel 显示日期:QLabel 默认不省略,只会在控件外溢出裁切;
    强制 setFixedWidth + Arial 字体,避免任何字体回退丢失字形。
    """
    dateChanged = pyqtSignal(str)

    def __init__(self, date: QDate = None, parent=None):
        super().__init__(parent)
        self._date = date or QDate.currentDate()

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # 用 QLabel,不是 QLineEdit:QLabel 不会把多余文字 elide 成 "..."
        self.label = QLabel(self._date.toString("yyyy-MM-dd"))
        # 强制 Arial:任何机器上 Arial 都有完整的 0-9 + -,不会出现 0 缺字形
        self.label.setFont(QFont("Arial", 11))
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setCursor(Qt.CursorShape.PointingHandCursor)
        layout.addWidget(self.label, 1)  # stretch=1 占满

        self.btn = QToolButton(self)
        self.btn.setText("▼")
        self.btn.setFixedHeight(28)
        self.btn.setFixedWidth(24)
        self.btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn.setStyleSheet(
            "QToolButton { border: none; border-left: 1px solid #d1d5db; "
            "background: #f8fafc; color: #6b7280; padding: 0; }"
            "QToolButton:hover { background: #eff6ff; color: #1e40af; }"
        )
        self.btn.clicked.connect(self._popup)
        layout.addWidget(self.btn)

        # 让点击 label 也能弹日历(用户友好)
        self.label.mousePressEvent = lambda e: self._popup()

        self.cal = QCalendarWidget(self)
        self.cal.setWindowFlags(Qt.WindowType.Popup)
        self.cal.setSelectedDate(self._date)
        self.cal.clicked.connect(self._on_picked)
        # 显式加大日历尺寸,防止两位数日期被截成 "..."
        self.cal.setMinimumSize(QSize(300, 240))

        # 固定高度 + 足够宽度,确保日期不会被挤压
        self.setFixedHeight(28)
        self.setMinimumWidth(170)

    def date(self) -> QDate:
        return self._date

    def date_str(self) -> str:
        return self._date.toString("yyyy-MM-dd")

    def setDate(self, date: QDate):
        self._date = date
        self.label.setText(date.toString("yyyy-MM-dd"))

    def _popup(self):
        self.cal.setSelectedDate(self._date)
        # 按 sizeHint 调整日历尺寸,确保日期数字完整可见
        self.cal.resize(self.cal.sizeHint())
        pos = self.mapToGlobal(self.rect().bottomLeft())
        self.cal.move(pos)
        self.cal.show()

    def _on_picked(self, date: QDate):
        self.setDate(date)
        self.cal.hide()
        self.dateChanged.emit(self.date_str())


class TransactionQueryWindow(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("销售记录查询")
        # 窗口宽度从 1280 收到 1080,让页面能完整看到
        self.setMinimumSize(1020, 520)
        self.all_data = []
        self.per_page = 10
        self.current_page = 0
        self.init_ui()
        self.load_all()
        # showEvent 钩子:每次显示时强制居中(应对 Qt 窗口管理器在 show 时重置位置)
        install_center_on_show(self, 1080, 600)

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 8)
        layout.setSpacing(8)

        # ── 筛选区(两行) ──
        filter_box = QFrame()
        filter_box.setObjectName("filterBox")
        filter_box.setStyleSheet(
            "QFrame#filterBox { background: #f8fafc; border: 1px solid #e5e7eb; border-radius: 4px; }"
        )
        filter_outer = QVBoxLayout(filter_box)
        filter_outer.setContentsMargins(10, 6, 10, 6)
        filter_outer.setSpacing(6)

        # 第一行:日期 + 类型 + 付款
        row1 = QHBoxLayout()
        row1.setSpacing(8)
        row1.addWidget(QLabel("起始日期:"))
        self.date_from = DateLineEdit(QDate.currentDate().addMonths(-1))
        self.date_from.setMinimumWidth(170)
        row1.addWidget(self.date_from)
        row1.addSpacing(8)
        row1.addWidget(QLabel("结束日期:"))
        self.date_to = DateLineEdit(QDate.currentDate())
        self.date_to.setMinimumWidth(170)
        row1.addWidget(self.date_to)
        row1.addSpacing(8)
        row1.addWidget(QLabel("类型:"))
        self.type_combo = QComboBox()
        self.type_combo.addItems(["全部", "进货", "销售"])
        self.type_combo.setFixedWidth(90)
        row1.addWidget(self.type_combo)
        row1.addSpacing(8)
        row1.addWidget(QLabel("付款:"))
        self.pay_combo = QComboBox()
        self.pay_combo.addItems(["全部", "未付款", "已付款", "部分付款"])
        self.pay_combo.setFixedWidth(100)
        row1.addWidget(self.pay_combo)
        row1.addStretch()
        filter_outer.addLayout(row1)

        # 第二行:名称/客户/操作员 + 按钮
        row2 = QHBoxLayout()
        row2.setSpacing(8)
        row2.addWidget(QLabel("商品名称:"))
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("模糊搜索")
        self.name_edit.setFixedWidth(150)
        row2.addWidget(self.name_edit)
        row2.addWidget(QLabel("客户姓名:"))
        self.cust_edit = QLineEdit()
        self.cust_edit.setFixedWidth(120)
        row2.addWidget(self.cust_edit)
        row2.addWidget(QLabel("操作员:"))
        self.op_edit = QLineEdit()
        self.op_edit.setFixedWidth(100)
        row2.addWidget(self.op_edit)
        row2.addStretch()

        self.filter_btn = QPushButton("筛选")
        self.filter_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.filter_btn.clicked.connect(self.apply_filter)
        primary_button(self.filter_btn)
        row2.addWidget(self.filter_btn)

        self.reset_btn = QPushButton("重置")
        self.reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.reset_btn.clicked.connect(self.reset_filter)
        row2.addWidget(self.reset_btn)
        filter_outer.addLayout(row2)

        layout.addWidget(filter_box)

        # ── 表格 ──
        self.table = QTableWidget()
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        # 允许点击表头(用于 ☑ 全选切换)
        self.table.horizontalHeader().setSectionsClickable(True)
        self.table.horizontalHeader().sectionClicked.connect(self._on_header_clicked)
        # 行高 36(默认 44 偏大,压一点让分页在窗口缩小后仍可见)
        self.table.verticalHeader().setDefaultSectionSize(36)
        self.table.setColumnCount(13)
        self.table.setHorizontalHeaderLabels([
            "☑", "日期时间", "类型", "商品名称", "型号",
            "数量", "单价", "金额", "操作员",
            "客户姓名", "客户电话", "付款状态", "已付金额"
        ])
        self.table.setColumnWidth(0, 36)  # checkbox
        layout.addWidget(self.table)

        # ── 分页 + 状态栏(底栏) ──
        bottom_bar = QHBoxLayout()
        bottom_bar.setSpacing(8)

        self.status_label = QLabel("共 0 条记录")
        self.status_label.setStyleSheet("color: #6b7280; font-size: 12px;")
        bottom_bar.addWidget(self.status_label)
        bottom_bar.addSpacing(20)

        bottom_bar.addWidget(QLabel("每页"))
        self.page_size_combo = QComboBox()
        self.page_size_combo.addItems(["10", "20", "40", "80", "100"])
        self.page_size_combo.setCurrentText("10")
        self.page_size_combo.setFixedWidth(80)
        self.page_size_combo.currentIndexChanged.connect(self._on_page_size_changed)
        bottom_bar.addWidget(self.page_size_combo)
        bottom_bar.addWidget(QLabel("条"))

        bottom_bar.addSpacing(8)
        self.prev_btn = QPushButton("上一页")
        self.prev_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.prev_btn.clicked.connect(self._prev_page)
        bottom_bar.addWidget(self.prev_btn)
        self.page_label = QLabel("第 0/0 页")
        self.page_label.setStyleSheet("padding: 0 8px; color: #6b7280;")
        bottom_bar.addWidget(self.page_label)
        self.next_btn = QPushButton("下一页")
        self.next_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.next_btn.clicked.connect(self._next_page)
        bottom_bar.addWidget(self.next_btn)

        bottom_bar.addStretch()
        self.export_btn = QPushButton("导出Excel")
        self.export_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.export_btn.clicked.connect(self.export_excel)
        bottom_bar.addWidget(self.export_btn)

        self.print_btn = QPushButton("打印")
        self.print_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.print_btn.clicked.connect(self.print_preview)
        bottom_bar.addWidget(self.print_btn)

        close_btn = QPushButton("关闭")
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.clicked.connect(self.close)
        bottom_bar.addWidget(close_btn)
        layout.addLayout(bottom_bar)

        # 列宽比例(总 1006,适配 1080 宽窗口,避免出现横向滚动条)
        col_widths = [36, 130, 50, 110, 80, 50, 70, 80, 70, 80, 90, 70, 80]
        for i, w in enumerate(col_widths):
            self.table.setColumnWidth(i, w)

    def _get_filters(self):
        date_from = self.date_from.date_str()
        date_to = self.date_to.date_str()
        typ_map = {"全部": None, "进货": "buy", "销售": "sell"}
        typ = typ_map.get(self.type_combo.currentText())
        pay_map = {"全部": None, "未付款": "未付款", "已付款": "已付款", "部分付款": "部分付款"}
        payment_status = pay_map.get(self.pay_combo.currentText())
        return {
            "date_from": date_from,
            "date_to": date_to,
            "typ": typ,
            "product_name": self.name_edit.text().strip() or None,
            "customer_name": self.cust_edit.text().strip() or None,
            "payment_status": payment_status,
        }

    def apply_filter(self):
        from models.database import get_transactions
        kw = self._get_filters()
        self.all_data = get_transactions(**kw)
        self.current_page = 0
        self.populate_table()

    def reset_filter(self):
        self.type_combo.setCurrentIndex(0)
        self.pay_combo.setCurrentIndex(0)
        self.name_edit.clear()
        self.cust_edit.clear()
        self.op_edit.clear()
        self.date_from.setDate(QDate.currentDate().addMonths(-1))
        self.date_to.setDate(QDate.currentDate())
        self.load_all()

    def load_all(self):
        from models.database import get_transactions
        self.all_data = get_transactions()
        self.current_page = 0
        self.populate_table()

    def _total_pages(self):
        if self.per_page <= 0:
            return 0
        return (len(self.all_data) + self.per_page - 1) // self.per_page

    def _on_check_changed(self):
        checked = self._get_checked_rows()
        has_checked = len(checked) > 0
        self.print_btn.setEnabled(has_checked)
        self.export_btn.setEnabled(has_checked)
        self._sync_header_checkbox()

    def _is_row_checked(self, row: int) -> bool:
        """判断指定行的复选框是否已勾选"""
        w = self.table.cellWidget(row, 0)
        if not w:
            return False
        return any(cb.checkState() == Qt.CheckState.Checked
                   for cb in w.findChildren(QCheckBox))

    def _sync_header_checkbox(self):
        """根据当前页所有行的勾选状态,更新表头第一列字符:☐/☑/☒"""
        header_item = self.table.horizontalHeaderItem(0)
        if header_item is None:
            return
        total = self.table.rowCount()
        if total == 0:
            header_item.setText("☐")
            return
        checked = sum(1 for r in range(total) if self._is_row_checked(r))
        if checked == 0:
            header_item.setText("☐")
        elif checked == total:
            header_item.setText("☑")
        else:
            header_item.setText("☒")

    def _on_header_clicked(self, index: int):
        """点击表头第一列(☑)时:全选当前页 / 全不选当前页"""
        if index != 0:
            return
        total = self.table.rowCount()
        if total == 0:
            return
        # 当前是否全部已选 → 决定切换方向
        all_checked = all(self._is_row_checked(r) for r in range(total))
        target = (Qt.CheckState.Unchecked if all_checked
                  else Qt.CheckState.Checked)
        # 静默切换所有行,避免触发 N 次 _on_check_changed
        self.table.blockSignals(True)
        for r in range(total):
            w = self.table.cellWidget(r, 0)
            if not w:
                continue
            for cb in w.findChildren(QCheckBox):
                cb.blockSignals(True)
                cb.setCheckState(target)
                cb.blockSignals(False)
        self.table.blockSignals(False)
        # 手动同步表头字符 + 按钮可用状态
        self._sync_header_checkbox()
        self._on_check_changed()

    def _get_checked_rows(self):
        checked = []
        for r in range(self.table.rowCount()):
            w = self.table.cellWidget(r, 0)
            if w and any(cb.checkState() == Qt.CheckState.Checked
                         for cb in w.findChildren(QCheckBox)):
                # get all row values from table (col 1-12)
                row_vals = [self.table.item(r, j).text() if self.table.item(r, j) else ""
                            for j in range(1, 13)]
                # find matching record - match by date+type+product+quantity (more unique)
                for rec in self.all_data:
                    created = (rec.get("created_at") or "")[:19]
                    qty = str(rec["quantity"])
                    price = f"{rec['price']:,.2f}"
                    if (created == row_vals[0] and
                        qty == row_vals[4] and
                        price == row_vals[5]):
                        checked.append(rec)
                        break
        return checked

    def _update_page_buttons(self):
        total = self._total_pages()
        current = self.current_page + 1
        self.page_label.setText(f"第 {current}/{total} 页")
        self.prev_btn.setEnabled(current > 1)
        self.next_btn.setEnabled(current < total)

    def _prev_page(self):
        if self.current_page > 0:
            self.current_page -= 1
            self.populate_table()

    def _next_page(self):
        if self.current_page < self._total_pages() - 1:
            self.current_page += 1
            self.populate_table()

    def _on_page_size_changed(self):
        text = self.page_size_combo.currentText()
        self.per_page = int(text)
        self.current_page = 0
        self.populate_table()

    def populate_table(self):
        total = len(self.all_data)
        pages = self._total_pages()

        # Compute totals from ALL data
        total_qty = sum(r["quantity"] for r in self.all_data)
        total_amount = sum(r["quantity"] * r["price"] for r in self.all_data)
        self.status_label.setText(
            f"共 {total} 条  |  总数量: {total_qty}  |  总金额: {total_amount:,.2f}"
        )

        # Slice current page
        start = self.current_page * self.per_page
        end = start + self.per_page
        page_data = self.all_data[start:end]

        self.table.blockSignals(True)
        self.table.setRowCount(len(page_data))

        for i, row in enumerate(page_data):
            # 复选框
            cb = QCheckBox()
            cb.setCheckState(Qt.CheckState.Unchecked)
            cb.stateChanged.connect(self._on_check_changed)
            w = QWidget()
            l = QHBoxLayout(w)
            l.addWidget(cb, alignment=Qt.AlignmentFlag.AlignCenter)
            l.setContentsMargins(0, 0, 0, 0)
            self.table.setCellWidget(i, 0, w)

            qty = row["quantity"]
            price = row["price"]
            amount = qty * price
            created = (row["created_at"] or "")[:19]
            typ_text = "进货" if row["type"] == "buy" else "销售"

            items = [
                created,
                typ_text,
                row["product_name"] or "",
                row["product_model"] or "",
                str(qty),
                f"{price:,.2f}",
                f"{amount:,.2f}",
                row["operator"] or "",
                row["customer_name"] or "",
                row["customer_phone"] or "",
                row["payment_status"] or "",
                f"{row['paid_amount']:,.2f}",
            ]
            for j, v in enumerate(items):
                item = QTableWidgetItem(v)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(i, j + 1, item)

            # 客户姓名(列 9)、客户电话(列 10) 加 tooltip:
            # 即便被列宽省略,鼠标悬停也能看到完整内容
            cust_name = row["customer_name"] or ""
            cust_phone = row["customer_phone"] or ""
            if cust_name:
                self.table.item(i, 9).setToolTip(cust_name)
            if cust_phone:
                self.table.item(i, 10).setToolTip(cust_phone)

        self.table.blockSignals(False)
        self.table.resizeRowsToContents()
        self._sync_header_checkbox()
        self._update_page_buttons()

    def export_excel(self):
        checked = self._get_checked_rows()
        if not HAS_OPENPYXL:
            QMessageBox.warning(self, "提示", "未安装 openpyxl，无法导出Excel")
            return
        if not checked:
            QMessageBox.warning(self, "提示", "请先勾选要导出的记录")
            return

        from PyQt6.QtWidgets import QFileDialog
        fname = f"销售记录查询_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        path, _ = QFileDialog.getSaveFileName(self, "导出Excel", fname, "Excel Files (*.xlsx)")
        if not path:
            return

        wb = Workbook()
        ws = wb.active
        ws.title = "销售记录"

        headers = [
            "日期时间", "类型", "商品名称", "型号",
            "数量", "单价", "金额", "操作员",
            "客户姓名", "客户电话", "付款状态", "已付金额"
        ]
        ws.append(headers)
        header_font = ExcelFont(bold=True)
        for cell in ws[1]:
            cell.font = header_font

        for row in checked:
            qty = row["quantity"]
            price = row["price"]
            amount = qty * price
            created = (row["created_at"] or "")[:19]
            typ_text = "进货" if row["type"] == "buy" else "销售"
            ws.append([
                created, typ_text,
                row["product_name"] or "", row["product_model"] or "",
                qty, price, amount,
                row["operator"] or "",
                row["customer_name"] or "", row["customer_phone"] or "",
                row["payment_status"] or "", row["paid_amount"],
            ])

        total_qty = sum(r["quantity"] for r in checked)
        total_amount = sum(r["quantity"] * r["price"] for r in checked)
        ws.append([
            "合计", "", "", "",
            total_qty, "", total_amount, "", "", "", "", ""
        ])

        try:
            wb.save(path)
            QMessageBox.information(self, "成功", f"已导出: {path}")
        except Exception as e:
            QMessageBox.warning(self, "错误", f"保存失败:\n{e}")

    def _get_logo_path(self):
        if getattr(sys, "frozen", False):
            return os.path.join(sys._MEIPASS, "resources", "icons", "logo.png")
        return os.path.join(os.path.dirname(os.path.dirname(__file__)), "resources", "icons", "logo.png")

    def print_preview(self):
        """直接打印(用 QPrintDialog 选打印机,不走 QPrintPreviewDialog 预览)。

        之前用 QPrintPreviewDialog 会在中间弹一个预览窗口,用户嫌多此一举。
        现在直接弹系统打印对话框 → 选打印机 → 立刻打印到打印机/PDF。
        """
        checked = self._get_checked_rows()
        if not checked:
            QMessageBox.warning(self, "提示", "请先勾选要打印的记录")
            return
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        dlg = QPrintDialog(printer, self)
        dlg.setWindowTitle("打印销售记录")
        if dlg.exec() == QPrintDialog.DialogCode.Accepted:
            try:
                self._print_report(printer, checked)
            except Exception as e:
                import traceback
                QMessageBox.critical(
                    self, "打印失败",
                    f"打印过程中发生错误:\n{e}\n\n{traceback.format_exc()}"
                )

    def _print_report(self, printer, rows):
        """渲染销售记录查询报表到 printer。

        走 QTextDocument + QTextTable 原生 API(同 dialogs.py RecordDialog._print_report
        那条已验证过的路),不用直接 QPainter 画表格——手算行高/列宽/换页容易
        出现"全黑堆一起"等渲染异常,QTextDocument 内部排版稳。

        关键点(踩过坑):
        1. PyQt6 没有 QTextDocument.print_(),改用 QPainter + drawContents。
        2. painter.setWindow(0, 0, page_w_pt, page_h_pt) 必须设:
           默认 1 单位 = 1 device pixel(1200 DPI),QTextDocument 按 pt 排版,
           不设 setWindow 内容会画成 1/16.67 缩在左上角(memory: feedback-qtextdocument-print-scaling)。
        3. _insert_table 返回时 cursor 停在 table 最后一个 cell 里,
           必须重建 cursor 并 moveToEnd 跳到表格外再写汇总,否则汇总塞进 cell。
        4. 异常处理:Qt signal/slot 吞掉 Python 异常,必须在 slot 内 QMessageBox
           直接显示,不能 raise(memory: feedback-qt-signal-swallows-exceptions)。
        """
        painter = None
        try:
            page_rect = printer.pageRect(QPrinter.Unit.Point)
            page_w = page_rect.width()
            page_h = page_rect.height()
            if page_w <= 0 or page_h <= 0:
                page_w, page_h = 595, 842  # A4 fallback

            doc = QTextDocument()
            doc.setTextWidth(page_w)
            doc.setPageSize(QSizeF(page_w, page_h))

            cursor = QTextCursor(doc)

            # ① 标题:水平居中 + 11pt 加粗(用户要求比原 14pt 至少小 3 号)
            title = "销售记录查询报表"
            bf_title = QTextBlockFormat()
            bf_title.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            cf_title = QTextCharFormat()
            cf_title.setFont(QFont("Microsoft YaHei", 11, QFont.Weight.Bold))
            cursor.insertBlock(bf_title)
            cursor.insertText(title, cf_title)

            # ② 元信息:日期范围 + 打印时间(居中,灰色)
            range_text = (
                f"日期范围: {self.date_from.date_str()} ~ {self.date_to.date_str()}  |  "
                f"打印时间: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            )
            bf_meta = QTextBlockFormat()
            bf_meta.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            cf_meta = QTextCharFormat()
            cf_meta.setFont(QFont("Microsoft YaHei", 8))
            cf_meta.setForeground(QColor("#4b5563"))
            cursor.insertBlock(bf_meta)
            cursor.insertText(range_text, cf_meta)

            # ③ 数据表:用 QTextTable 原生 API(边框稳、列宽可控、居中)
            cursor.insertBlock(QTextBlockFormat())
            self._insert_query_table(cursor, rows)

            # ④ 汇总:必须重建 cursor 跳到表格外,否则被塞进最后一格
            cursor = QTextCursor(doc)
            cursor.movePosition(QTextCursor.MoveOperation.End)
            total_qty = sum(r["quantity"] for r in rows)
            total_amount = sum(r["quantity"] * r["price"] for r in rows)
            summary = (
                f"合计: {len(rows)} 条  |  总数量: {total_qty}  |  "
                f"总金额: ¥{total_amount:,.2f}"
            )
            bf_summary = QTextBlockFormat()
            bf_summary.setAlignment(Qt.AlignmentFlag.AlignLeft)
            bf_summary.setTopMargin(6)
            bf_summary.setLeftMargin(15)
            bf_summary.setRightMargin(15)
            cf_summary = QTextCharFormat()
            cf_summary.setFont(QFont("Microsoft YaHei", 8, QFont.Weight.Bold))
            cursor.insertBlock(bf_summary)
            cursor.insertText(summary, cf_summary)

            # ⑤ 渲染:painter.setWindow 关键
            painter = QPainter()
            if not painter.begin(printer):
                return
            try:
                painter.setWindow(0, 0, int(page_w), int(page_h))
                doc.drawContents(painter)
            finally:
                painter.end()
        except Exception as e:
            # Qt signal/slot 吞异常 → 直接 QMessageBox 显示,不能 raise
            import traceback
            if painter is not None:
                try:
                    painter.end()
                except Exception:
                    pass
            QMessageBox.critical(
                self, "打印失败",
                f"打印过程中发生错误:\n{e}\n\n{traceback.format_exc()}"
            )

    def _insert_query_table(self, cursor, rows):
        """销售记录查询的报表表格:12 列(QTextTable 原生 API)。"""
        border_brush = QBrush(QColor("black"))

        headers = ["日期时间", "类型", "商品名称", "型号",
                   "数量", "单价", "金额", "操作员",
                   "客户姓名", "电话", "状态", "已付"]
        # 列宽比例(%,总和 100)— 按内容长度分配
        # 时间/操作员/客户姓名/电话较长,数字列较短
        col_widths = [11, 5, 14, 9, 5, 7, 9, 7, 9, 9, 7, 8]

        n_cols = len(headers)
        n_rows = 1 + len(rows)

        # 表格级格式:95% 宽度给居中留 5% 空间
        tf = QTextTableFormat()
        tf.setBorder(1.0)
        tf.setBorderBrush(border_brush)
        tf.setBorderStyle(QTextFrameFormat.BorderStyle.BorderStyle_Solid)
        tf.setCellSpacing(0)
        tf.setCellPadding(2)
        tf.setWidth(QTextLength(QTextLength.Type.PercentageLength, 95))
        tf.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        tf.setColumnWidthConstraints(
            [QTextLength(QTextLength.Type.PercentageLength, w) for w in col_widths]
        )

        table = cursor.insertTable(n_rows, n_cols, tf)

        def write_cell(cell, text, *, bold=False, bg=None, font_pt=5, align_hcenter=True):
            tcf = QTextTableCellFormat()
            if bg:
                tcf.setBackground(QColor(bg))
            tcf.setBorder(0.6)
            tcf.setBorderBrush(border_brush)
            tcf.setBorderStyle(QTextFrameFormat.BorderStyle.BorderStyle_Solid)
            tcf.setPadding(1)
            cell.setFormat(tcf)
            cc = cell.firstCursorPosition()
            cf = QTextCharFormat()
            if bold:
                cf.setFontWeight(700)
            cf.setFont(QFont("Microsoft YaHei", font_pt))
            cc.insertText(str(text), cf)
            # block 对齐
            cc2 = cell.firstCursorPosition()
            bf = QTextBlockFormat()
            if align_hcenter:
                bf.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            else:
                bf.setAlignment(Qt.AlignmentFlag.AlignLeft)
            cc2.setBlockFormat(bf)

        # 表头:灰底加粗 5pt
        for c, h in enumerate(headers):
            write_cell(table.cellAt(0, c), h, bold=True, bg="#e5e7eb", font_pt=5)

        # 数据行:6pt 微软雅黑,完整内容(列宽自适应换行,不省略)
        for r_idx, r in enumerate(rows, 1):
            qty = r["quantity"]
            price = r["price"]
            amount = qty * price
            paid = r.get("paid_amount") or 0
            created = (r.get("created_at") or "")[:19] or "—"
            typ_text = "进货" if r["type"] == "buy" else "销售"
            values = [
                created,
                typ_text,
                r.get("product_name") or "—",
                r.get("product_model") or "—",
                str(qty),
                f"{price:,.2f}",
                f"{amount:,.2f}",
                r.get("operator") or "—",
                r.get("customer_name") or "—",
                r.get("customer_phone") or "—",
                r.get("payment_status") or "—",
                f"{paid:,.2f}",
            ]
            for c, v in enumerate(values):
                # 数字/时间列居中,文本列居左
                is_text_col = c in (2, 3, 7, 8, 9, 10)  # 商品名/型号/操作员/客户/电话/状态
                write_cell(table.cellAt(r_idx, c), v, font_pt=6,
                           align_hcenter=not is_text_col)