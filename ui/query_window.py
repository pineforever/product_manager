import os
import sys
import datetime

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QLineEdit, QComboBox, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QDateEdit, QToolBar, QMessageBox, QCheckBox, QWidget
)
from PyQt6.QtCore import Qt, QDate, QSize
from PyQt6.QtGui import QFont, QPixmap
from PyQt6.QtPrintSupport import QPrinter, QPrintPreviewDialog

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font as ExcelFont
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False


class TransactionQueryWindow(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("销售记录查询")
        self.setGeometry(100, 80, 1200, 620)
        self.setStyleSheet("QDialog { background: white; }")
        self.all_data = []
        self.per_page = 10
        self.current_page = 0
        self.init_ui()
        self.load_all()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(5)

        # ── 筛选工具栏 ──
        filter_bar = QToolBar()
        filter_bar.setIconSize(QSize(18, 18))
        layout.addWidget(filter_bar)

        filter_bar.addWidget(QLabel("起始日期"))
        self.date_from = QDateEdit()
        self.date_from.setCalendarPopup(True)
        self.date_from.setDate(QDate.currentDate().addMonths(-1))
        self.date_from.setDisplayFormat("yyyy-MM-dd")
        filter_bar.addWidget(self.date_from)

        filter_bar.addWidget(QLabel("结束日期"))
        self.date_to = QDateEdit()
        self.date_to.setCalendarPopup(True)
        self.date_to.setDate(QDate.currentDate())
        self.date_to.setDisplayFormat("yyyy-MM-dd")
        filter_bar.addWidget(self.date_to)

        filter_bar.addSeparator()

        filter_bar.addWidget(QLabel("类型"))
        self.type_combo = QComboBox()
        self.type_combo.addItems(["全部", "进货", "销售"])
        filter_bar.addWidget(self.type_combo)

        filter_bar.addWidget(QLabel("付款状态"))
        self.pay_combo = QComboBox()
        self.pay_combo.addItems(["全部", "未付款", "已付款", "部分付款"])
        filter_bar.addWidget(self.pay_combo)

        # 第二行筛选
        grid = QGridLayout()
        grid.setSpacing(8)
        row = 0

        grid.addWidget(QLabel("商品名称"), row, 0)
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("模糊搜索")
        grid.addWidget(self.name_edit, row, 1)

        grid.addWidget(QLabel("客户姓名"), row, 2)
        self.cust_edit = QLineEdit()
        grid.addWidget(self.cust_edit, row, 3)

        grid.addWidget(QLabel("操作员"), row, 4)
        self.op_edit = QLineEdit()
        grid.addWidget(self.op_edit, row, 5)

        row += 1
        btn_row = QHBoxLayout()
        self.filter_btn = QPushButton("筛选")
        self.filter_btn.clicked.connect(self.apply_filter)
        self.reset_btn = QPushButton("重置")
        self.reset_btn.clicked.connect(self.reset_filter)
        btn_row.addWidget(self.filter_btn)
        btn_row.addWidget(self.reset_btn)
        btn_row.addStretch()
        grid.addLayout(btn_row, row, 0, 1, 6)

        layout.addLayout(grid)

        # ── 表格 ──
        self.table = QTableWidget()
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table.setColumnCount(13)
        self.table.setHorizontalHeaderLabels([
            "☑", "日期时间", "类型", "商品名称", "型号",
            "数量", "单价", "金额", "操作员",
            "客户姓名", "客户电话", "付款状态", "已付金额"
        ])
        self.table.setColumnWidth(0, 36)  # checkbox
        layout.addWidget(self.table)

        # ── 分页工具栏 ──
        page_bar = QToolBar()
        page_bar.setMovable(False)
        page_bar.setIconSize(QSize(16, 16))
        layout.addWidget(page_bar)

        page_bar.addWidget(QLabel("每页"))
        self.page_size_combo = QComboBox()
        self.page_size_combo.addItems(["10", "20", "40", "80", "100"])
        self.page_size_combo.setCurrentText("10")
        self.page_size_combo.setMinimumWidth(80)
        
        self.page_size_combo.currentIndexChanged.connect(self._on_page_size_changed)
        page_bar.addWidget(self.page_size_combo)
        page_bar.addWidget(QLabel("条"))
        page_bar.addSeparator()
        self.prev_btn = QPushButton("上一页")
        self.prev_btn.clicked.connect(self._prev_page)
        page_bar.addWidget(self.prev_btn)
        self.page_label = QLabel("第 0/0 页")
        page_bar.addWidget(self.page_label)
        self.next_btn = QPushButton("下一页")
        self.next_btn.clicked.connect(self._next_page)
        page_bar.addWidget(self.next_btn)

        # ── 底部工具栏 ──
        toolbar = QToolBar()
        toolbar.setIconSize(QSize(18, 18))
        layout.addWidget(toolbar)

        self.status_label = QLabel("共 0 条记录")
        toolbar.addWidget(self.status_label)
        toolbar.addSeparator()

        self.export_btn = QPushButton("导出Excel")
        self.export_btn.clicked.connect(self.export_excel)
        toolbar.addWidget(self.export_btn)

        self.print_btn = QPushButton("打印")
        self.print_btn.clicked.connect(self.print_preview)
        toolbar.addWidget(self.print_btn)

        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(self.close)
        toolbar.addWidget(close_btn)

        # 列宽比例
        col_widths = [36, 140, 50, 120, 90, 50, 70, 80, 70, 80, 90, 70, 80]
        for i, w in enumerate(col_widths):
            self.table.setColumnWidth(i, w)

    def _get_filters(self):
        date_from = self.date_from.date().toString("yyyy-MM-dd")
        date_to = self.date_to.date().toString("yyyy-MM-dd")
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

        self.table.blockSignals(False)
        self.table.resizeRowsToContents()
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
        checked = self._get_checked_rows()
        if not checked:
            QMessageBox.warning(self, "提示", "请先勾选要打印的记录")
            return
        try:
            printer = QPrinter(QPrinter.PrinterMode.HighResolution)
            dlg = QPrintPreviewDialog(printer, self)
            dlg.setWindowTitle("打印预览")
            dlg.paintRequested.connect(lambda p: self._print_report(p, checked))
            dlg.exec()
        except Exception as e:
            import traceback
            QMessageBox.critical(self, "错误", f"打印失败:\n{e}\n{traceback.format_exc()}")

    def _print_report(self, printer, rows):
        try:
            dpi = printer.resolution()
            pt_to_px = dpi / 72.0

            def to_px_y(y_pt):
                return int(y_pt * pt_to_px)

            def to_px_x(x_pt):
                return int(x_pt * pt_to_px)

            page_rect = printer.pageRect(QPrinter.Unit.Point)
            page_w = float(page_rect.width())
            content_w = 400.0  # pt
            left = (page_w - content_w) / 2.0
            right = left + content_w

            body_font = QFont("Microsoft YaHei", 9)
            bold_font = QFont("Microsoft YaHei", 10, QFont.Weight.Bold)
            title_font = QFont("Microsoft YaHei", 14, QFont.Weight.Bold)
            small_font = QFont("Microsoft YaHei", 8)

            body_lh_px = QFontMetrics(body_font).height()
            body_lh_pt = body_lh_px / pt_to_px

            painter = QPainter()
            if not painter.begin(printer):
                return

            logo_path = self._get_logo_path()
            if os.path.exists(logo_path):
                logo = QPixmap(logo_path)
                if not logo.isNull():
                    logo_h = 40
                    logo_w = int(logo_h * logo.width() / logo.height())
                    painter.drawPixmap(to_px_x(left), 10, logo_w, logo_h, logo)

            y_pt = 60.0

            painter.setFont(title_font)
            tfm = QFontMetrics(title_font)
            title_text = "销售记录查询报表"
            fw = tfm.horizontalAdvance(title_text)
            x_pt_center = (page_w - fw / pt_to_px) / 2.0
            painter.drawText(to_px_x(x_pt_center), to_px_y(y_pt) + tfm.ascent(), title_text)
            y_pt += body_lh_pt * 2.0

            painter.setFont(small_font)
            sfm = QFontMetrics(small_font)
            date_str = (f"查询日期: {self.date_from.date().toString('yyyy-MM-dd')} "
                        f"~ {self.date_to.date().toString('yyyy-MM-dd')}")
            painter.drawText(to_px_x(left), to_px_y(y_pt) + sfm.ascent(), date_str)
            y_pt += body_lh_pt * 1.2

            print_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            painter.drawText(to_px_x(left), to_px_y(y_pt) + sfm.ascent(),
                             f"打印时间: {print_time}")
            y_pt += body_lh_pt * 1.5

            painter.setFont(bold_font)
            fm = QFontMetrics(bold_font)
            col_labels = ["日期时间", "类型", "商品名称", "型号",
                          "数量", "单价", "金额", "操作员",
                          "客户姓名", "电话", "状态", "已付"]
            col_widths_pt = [50, 28, 50, 40, 28, 35, 42, 35, 40, 42, 32, 38]
            total_col_pt = sum(col_widths_pt)
            scale = content_w / total_col_pt  # >1 means table is wider than content_w
            # scale < 1 means shrink

            # header: x in pt
            x_pt = left
            for idx, cw in enumerate(col_widths_pt):
                cw_px = int(cw * scale * pt_to_px)
                painter.drawRect(to_px_x(x_pt), to_px_y(y_pt), cw_px, int(fm.height() * 1.2))
                painter.drawText(to_px_x(x_pt) + 2, to_px_y(y_pt) + fm.ascent() + 1, col_labels[idx])
                x_pt += cw

            y_pt += fm.height() * 1.3
            row_h = body_lh_pt * 1.1

            painter.setFont(body_font)
            bfm = QFontMetrics(body_font)
            page_h = float(page_rect.height())

            for ri, row in enumerate(rows):
                if y_pt + row_h > page_h - 40:
                    printer.newPage()
                    y_pt = 30.0
                    painter.setFont(bold_font)
                    x_pt = left
                    for idx, cw in enumerate(col_widths_pt):
                        cw_px = int(cw * scale * pt_to_px)
                        painter.drawRect(to_px_x(x_pt), to_px_y(y_pt), cw_px, int(fm.height() * 1.2))
                        painter.drawText(to_px_x(x_pt) + 2, to_px_y(y_pt) + fm.ascent() + 1, col_labels[idx])
                        x_pt += cw
                    y_pt += fm.height() * 1.3
                    painter.setFont(body_font)

                x_pt = left
                qty = row["quantity"]
                price = row["price"]
                amount = qty * price
                created = (row["created_at"] or "")[:19]
                typ = "进货" if row["type"] == "buy" else "销售"
                values = [
                    created, typ, row["product_name"] or "", row["product_model"] or "",
                    str(qty), f"{price:,.2f}", f"{amount:,.2f}",
                    row["operator"] or "", row["customer_name"] or "",
                    row["customer_phone"] or "", row["payment_status"] or "",
                    f"{row['paid_amount']:,.2f}",
                ]
                for cw, val in zip(col_widths_pt, values):
                    cw_px = int(cw * scale * pt_to_px)
                    elided = bfm.elidedText(val, Qt.TextElideMode.ElideRight, cw_px - 4)
                    painter.drawText(to_px_x(x_pt) + 2, to_px_y(y_pt) + bfm.ascent(), elided)
                    x_pt += cw

                painter.drawLine(to_px_x(left), to_px_y(y_pt + row_h),
                                 to_px_x(right), to_px_y(y_pt + row_h))
                y_pt += row_h

            y_pt += body_lh_pt * 0.5
            painter.setFont(bold_font)
            total_qty = sum(r["quantity"] for r in rows)
            total_amount = sum(r["quantity"] * r["price"] for r in rows)
            summary = f"合计: {len(rows)} 条  |  总数量: {total_qty}  |  总金额: {total_amount:,.2f}"
            painter.drawText(to_px_x(left), to_px_y(y_pt) + bfm.ascent(), summary)

            painter.end()
        except Exception as e:
            import traceback
            try:
                painter.end()
            except:
                pass
            raise RuntimeError(f"打印失败:\n{e}\n{traceback.format_exc()}") from e
            import traceback
            try:
                painter.end()
            except:
                pass
            raise RuntimeError(f"打印失败:\n{e}\n{traceback.format_exc()}") from e
            import traceback
            try:
                painter.end()
            except:
                pass
            raise RuntimeError(f"打印失败:\n{e}\n{traceback.format_exc()}") from e