import os
from datetime import datetime
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QLineEdit, QTextEdit,
    QPushButton, QMessageBox, QSpinBox, QDoubleSpinBox,
    QComboBox, QFileDialog, QTabWidget, QTableWidget, QTableWidgetItem, QHeaderView,
    QInputDialog, QWidget, QCheckBox
)
from PyQt6.QtCore import Qt, pyqtSlot, QSizeF, QMarginsF, QDate
from PyQt6.QtGui import QPixmap, QPainter, QFont, QPageSize, QPageLayout, QTextDocument, QTextCursor, QTextTable, QTextTableFormat, QTextTableCellFormat, QTextBlockFormat, QTextCharFormat, QTextLength, QColor, QTextFormat, QTextTableFormat, QTextTableCellFormat, QTextBlockFormat, QTextCharFormat, QTextLength, QColor, QTextFormat, QGuiApplication, QFontMetrics
from PyQt6.QtPrintSupport import QPrinter, QPrintDialog

from ui.style import primary_button, center_on_screen, install_center_on_show
from models.database import get_products_by_category, get_all_products
from ui.categories import CATEGORIES
from ui.query_window import DateLineEdit, TransactionQueryWindow


# ============================================================
# 商品新增/编辑弹窗
# ============================================================
class ProductDialog(QDialog):
    def __init__(self, product=None, is_admin=True):
        super().__init__()
        self.product = product
        self.is_admin = is_admin
        self.image_path = product.get("image_path", "") if product else ""
        self.init_ui()
        if product:
            self.load_data()

    def init_ui(self):
        self.setWindowTitle("编辑商品" if self.product else "新增商品")
        self.setFixedSize(540, 600)
        self.setModal(True)

        layout = QVBoxLayout()
        layout.setSpacing(10)

        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(10)

        self.name_input   = self._row(grid, "名称 *:", 0, QLineEdit(placeholderText="商品名称"))
        self.model_input  = self._row(grid, "型号:", 1, QLineEdit(placeholderText="型号"))
        self.location_input = self._row(grid, "所在位置:", 2, QLineEdit(placeholderText="存放位置"))
        self.stock_spin   = self._spin(grid, "库存 *:", 3, 0, 999999)
        self.price_spin   = self._dspin(grid, "单价 *:", 4, 0, 99999999)

        # 进价（仅管理员可见）
        self.cost_spin = self._dspin(grid, "进价:", 5, 0, 99999999)
        self.cost_spin.setVisible(self.is_admin)
        grid.itemAtPosition(5, 0).widget().setVisible(self.is_admin)
        if not self.is_admin:
            self.cost_spin.setEnabled(False)
            self.cost_spin.setStyleSheet("background:#f8fafc; color:#9ca3af;")

        # 供货商信息（仅管理员可见）
        self.supplier_input = self._row(grid, "供货商:", 6, QLineEdit(placeholderText="供货商名称"))
        self.supplier_input.setVisible(self.is_admin)
        grid.itemAtPosition(6, 0).widget().setVisible(self.is_admin)

        self.supplier_phone_input = self._row(grid, "供货商电话:", 7, QLineEdit(placeholderText="供货商电话"))
        self.supplier_phone_input.setVisible(self.is_admin)
        grid.itemAtPosition(7, 0).widget().setVisible(self.is_admin)

        layout.addLayout(grid)

        # 图片上传行
        img_row = QHBoxLayout()
        img_lbl = QLabel("商品图片:")
        img_lbl.setFixedWidth(90)
        img_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.img_path_input = QLineEdit()
        self.img_path_input.setPlaceholderText("点击选择图片...")
        self.img_path_input.setReadOnly(True)
        self.img_path_input.setText(self.image_path)
        self.img_preview = QLabel("无图片")
        self.img_preview.setFixedSize(80, 80)
        self.img_preview.setStyleSheet("border:1px solid #d1d5db; background:#f8fafc; color:#9ca3af; font-size:11px;")
        self.img_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if self.image_path and os.path.exists(self.image_path):
            pix = QPixmap(self.image_path).scaled(80, 80, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self.img_preview.setPixmap(pix)
            self.img_preview.setText("")
            self.img_preview.setStyleSheet("border:1px solid #d1d5db;")
        browse_btn = QPushButton("选择图片")
        browse_btn.setFixedWidth(80)
        browse_btn.clicked.connect(self.browse_image)
        img_row.addWidget(img_lbl)
        img_row.addWidget(self.img_path_input)
        img_row.addWidget(QLabel("预览:"))
        img_row.addWidget(self.img_preview)
        img_row.addWidget(browse_btn)
        layout.addLayout(img_row)

        # 备注
        remark_row = QHBoxLayout()
        remark_lbl = QLabel("备注:")
        remark_lbl.setFixedWidth(90)
        remark_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        self.remark_input = QTextEdit()
        self.remark_input.setPlaceholderText("备注（可选）")
        self.remark_input.setFixedHeight(60)
        remark_row.addWidget(remark_lbl)
        remark_row.addWidget(self.remark_input)
        layout.addLayout(remark_row)

        # 弹性空间:把按钮推到 dialog 底部
        layout.addStretch(1)

        # 按钮
        btns = QHBoxLayout()
        btns.addStretch()
        save_btn = QPushButton("保存")
        save_btn.setFixedSize(90, 34)
        save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        save_btn.clicked.connect(self.validate)
        primary_button(save_btn)
        cancel_btn = QPushButton("取消")
        cancel_btn.setFixedSize(90, 34)
        cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel_btn.clicked.connect(self.reject)
        btns.addWidget(save_btn)
        btns.addWidget(cancel_btn)
        layout.addLayout(btns)

        self.setLayout(layout)
        # showEvent 钩子:每次显示时强制居中(应对 Qt 窗口管理器在 show 时重置位置)
        install_center_on_show(self, 540, 600)

    def _row(self, grid, label, row, widget):
        lbl = QLabel(label)
        lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lbl.setFixedWidth(90)
        grid.addWidget(lbl, row, 0)
        grid.addWidget(widget, row, 1)
        return widget

    def _spin(self, grid, label, row, mn, mx):
        lbl = QLabel(label)
        lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lbl.setFixedWidth(90)
        s = QSpinBox()
        s.setRange(mn, mx)
        s.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        grid.addWidget(lbl, row, 0)
        grid.addWidget(s, row, 1)
        return s

    def _dspin(self, grid, label, row, mn, mx):
        lbl = QLabel(label)
        lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lbl.setFixedWidth(90)
        s = QDoubleSpinBox()
        s.setRange(mn, mx)
        s.setDecimals(2)
        s.setButtonSymbols(QDoubleSpinBox.ButtonSymbols.NoButtons)
        grid.addWidget(lbl, row, 0)
        grid.addWidget(s, row, 1)
        return s

    def browse_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择商品图片", "", "图片文件 (*.png *.jpg *.jpeg *.bmp *.gif)")
        if path:
            self.image_path = path
            self.img_path_input.setText(path)
            pix = QPixmap(path).scaled(80, 80, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self.img_preview.setPixmap(pix)
            self.img_preview.setText("")
            self.img_preview.setStyleSheet("border:1px solid #d1d5db;")

    def load_data(self):
        self.name_input.setText(self.product.get("name", ""))
        self.model_input.setText(self.product.get("model", ""))
        self.location_input.setText(self.product.get("location", ""))
        self.stock_spin.setValue(self.product.get("stock", 0))
        self.price_spin.setValue(self.product.get("price", 0))
        self.cost_spin.setValue(self.product.get("cost", 0))
        self.supplier_input.setText(self.product.get("supplier", ""))
        self.supplier_phone_input.setText(self.product.get("supplier_phone", ""))
        self.remark_input.setText(self.product.get("remark", ""))
        img = self.product.get("image_path", "")
        if img and os.path.exists(img):
            self.image_path = img
            self.img_path_input.setText(img)
            pix = QPixmap(img).scaled(80, 80, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self.img_preview.setPixmap(pix)
            self.img_preview.setText("")

    def validate(self):
        if not self.name_input.text().strip():
            QMessageBox.warning(self, "提示", "请输入商品名称")
            return
        self.accept()

    def get_data(self):
        return {
            "name":           self.name_input.text().strip(),
            "model":          self.model_input.text().strip(),
            "location":       self.location_input.text().strip(),
            "stock":          self.stock_spin.value(),
            "price":          self.price_spin.value(),
            "cost":           self.cost_spin.value() if self.is_admin else (self.product["cost"] if self.product else 0),
            "supplier":       self.supplier_input.text().strip() if self.is_admin else "",
            "supplier_phone": self.supplier_phone_input.text().strip() if self.is_admin else "",
            "image_path":     self.image_path,
            "remark":         self.remark_input.toPlainText().strip(),
        }


# ============================================================
# 进货/销货弹窗
# ============================================================
class TransDialog(QDialog):
    def __init__(self, product, trans_type):
        super().__init__()
        self.product = product
        self.trans_type = trans_type
        self.sale_no = ""
        self.init_ui()

    def init_ui(self):
        title = "进货" if self.trans_type == "buy" else "销货"
        self.setWindowTitle(f"商品{title}")
        self.setFixedSize(480, self.trans_type == "sell" and 500 or 320)
        self.setModal(True)

        layout = QVBoxLayout()
        layout.setSpacing(12)

        # 商品基本信息
        info = QLabel(f"商品: {self.product['name']}  型号: {self.product['model']}")
        info.setStyleSheet("color:#374151; font-size:13px; padding:6px 8px; background:#f8fafc; border-radius:4px;")
        layout.addWidget(info)

        # 单价/数量/总金额
        g = QGridLayout()
        g.setHorizontalSpacing(10)
        g.setVerticalSpacing(10)

        lbl_price = QLabel("单价:")
        lbl_price.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lbl_price.setFixedWidth(80)
        self.price_val = QLabel(f"¥{self.product['price']:.2f}")
        self.price_val.setStyleSheet("font-size:18px; font-weight:600; color:#16a34a;")
        g.addWidget(lbl_price, 0, 0)
        g.addWidget(self.price_val, 0, 1)

        lbl_qty = QLabel("数量:")
        lbl_qty.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lbl_qty.setFixedWidth(80)
        self.qty_spin = QSpinBox()
        self.qty_spin.setRange(1, 999999)
        self.qty_spin.setValue(1)
        self.qty_spin.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        self.qty_spin.setFixedWidth(140)
        self.qty_spin.valueChanged.connect(self._update_total)
        g.addWidget(lbl_qty, 1, 0)
        g.addWidget(self.qty_spin, 1, 1)

        lbl_total = QLabel("总金额:")
        lbl_total.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lbl_total.setFixedWidth(80)
        self.total_label = QLabel("¥0.00")
        self.total_label.setStyleSheet("font-size:22px; font-weight:600; color:#dc2626;")
        g.addWidget(lbl_total, 2, 0)
        g.addWidget(self.total_label, 2, 1)
        layout.addLayout(g)

        # 销货附加：客户信息
        if self.trans_type == "sell":
            sep = QLabel()
            sep.setText("<hr>")
            layout.addWidget(sep)

            cg = QGridLayout()
            cg.setHorizontalSpacing(10)
            cg.setVerticalSpacing(8)

            self.cname_input   = self._cg_row(cg, "客户姓名:", 0, QLineEdit(placeholderText="客户姓名"))
            self.caddr_input  = self._cg_row(cg, "客户住址:", 1, QLineEdit(placeholderText="客户住址"))
            self.cphone_input = self._cg_row(cg, "客户电话:", 2, QLineEdit(placeholderText="客户电话"))

            lbl_pay = QLabel("付款情况:")
            lbl_pay.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            lbl_pay.setFixedWidth(80)
            self.pay_combo = QComboBox()
            self.pay_combo.addItems(["付全款", "未付款", "部分付款"])
            self.pay_combo.setFixedWidth(200)
            self.pay_combo.currentIndexChanged.connect(self._on_pay_changed)
            cg.addWidget(lbl_pay, 3, 0)
            cg.addWidget(self.pay_combo, 3, 1)

            self.paid_lbl = QLabel("付款金额:")
            self.paid_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.paid_lbl.setFixedWidth(80)
            self.paid_lbl.setVisible(False)
            self.paid_spin = QDoubleSpinBox()
            self.paid_spin.setRange(0, 99999999)
            self.paid_spin.setDecimals(2)
            self.paid_spin.setButtonSymbols(QDoubleSpinBox.ButtonSymbols.NoButtons)
            self.paid_spin.setFixedWidth(200)
            self.paid_spin.setVisible(False)
            cg.addWidget(self.paid_lbl, 4, 0)
            cg.addWidget(self.paid_spin, 4, 1)

            self.sale_no = f"ST{datetime.now().strftime('%Y%m%d%H%M%S')}"
            lbl_no = QLabel("销售编号:")
            lbl_no.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            lbl_no.setFixedWidth(80)
            self.sale_no_val = QLabel(self.sale_no)
            self.sale_no_val.setStyleSheet("color:#1e40af; font-weight:600; font-size:14px;")
            cg.addWidget(lbl_no, 5, 0)
            cg.addWidget(self.sale_no_val, 5, 1)

            layout.addLayout(cg)

        layout.addStretch()

        # 按钮行
        btns = QHBoxLayout()
        btns.addStretch()
        ok_btn = QPushButton("确定")
        ok_btn.setFixedSize(80, 34)
        ok_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        ok_btn.clicked.connect(self._on_accept)
        primary_button(ok_btn)
        cancel_btn = QPushButton("取消")
        cancel_btn.setFixedSize(80, 34)
        cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel_btn.clicked.connect(self.reject)
        btns.addWidget(ok_btn)
        btns.addWidget(cancel_btn)
        layout.addLayout(btns)

        self.setLayout(layout)
        self._update_total()

    def _cg_row(self, grid, label, row, widget):
        lbl = QLabel(label)
        lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lbl.setFixedWidth(80)
        grid.addWidget(lbl, row, 0)
        grid.addWidget(widget, row, 1)
        return widget

    def _update_total(self):
        self.total_label.setText(f"¥{self.qty_spin.value() * self.product['price']:.2f}")

    def _on_pay_changed(self, idx):
        is_partial = self.pay_combo.currentText() == "部分付款"
        self.paid_lbl.setVisible(is_partial)
        self.paid_spin.setVisible(is_partial)

    def get_data(self):
        payment = self.pay_combo.currentText() if hasattr(self, 'pay_combo') else "付全款"
        qty = self.qty_spin.value()
        price = self.product["price"]
        total = qty * price
        # 付款金额按状态自动决定:付全款=总额,未付款=0,部分付款=用户实际输入
        if payment == "付全款":
            paid = total
        elif payment == "未付款":
            paid = 0
        else:
            paid = self.paid_spin.value() if hasattr(self, 'paid_spin') else 0
        return {
            "quantity": qty,
            "price": price,
            "customer_name": self.cname_input.text().strip() if hasattr(self, 'cname_input') else "",
            "customer_address": self.caddr_input.text().strip() if hasattr(self, 'caddr_input') else "",
            "customer_phone": self.cphone_input.text().strip() if hasattr(self, 'cphone_input') else "",
            "payment_status": payment,
            "paid_amount": paid,
            "sale_no": self.sale_no,
        }

    def _on_accept(self):
        from models.database import record_transaction
        try:
            data = self.get_data()
            record_transaction(
                self.product["id"], self.product["name"], self.product.get("model", ""),
                self.trans_type, data["quantity"], data["price"],
                "admin",
                data.get("customer_name", ""), data.get("customer_address", ""),
                data.get("customer_phone", ""), data.get("payment_status", ""),
                data.get("paid_amount", 0), data.get("sale_no", "")
            )
        except Exception as e:
            import traceback
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.critical(self, "数据库错误", "保存失败:\n" + str(e))
            return
        from PyQt6.QtWidgets import QMessageBox
        if self.trans_type == "sell":
            printer = QPrinter(QPrinter.PrinterMode.HighResolution)
            dlg = QPrintDialog(printer)
            if dlg.exec() == QPrintDialog.DialogCode.Accepted:
                try:
                    self._print_lines(printer, self._build_print_lines(data))
                    QMessageBox.information(self, "完成", "销货已完成，打印已发送！")
                except Exception as e:
                    import traceback
                    QMessageBox.warning(self, "打印失败", "打印时出错:\n" + str(e))
            else:
                QMessageBox.information(self, "完成", "销货已保存，打印已取消。")
        else:
            QMessageBox.information(self, "完成", "进货已保存！")
        self.accept()

    def _build_print_lines(self, data):

        total = data["quantity"] * data["price"]
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        rows = [
            ("title", "【商品销货单】"),
            ("sep", None),
            # 第一行：客户 | 销售编号 | 电话
            ("field2", ("客户", data.get("customer_name", "—"), "销售编号", data["sale_no"], "电话", data.get("customer_phone", "—"))),
            # 第二行：地址 | 日期时间 | 摘要
            ("field2", ("地址", data.get("customer_address", "—"), "日期时间", now_str, "摘要", "")),
        ]
        if data.get("payment_status") == "部分付款":
            rows.append(("field2", (
                "付款情况", data.get("payment_status", "—"),
                "实付金额", f"¥{data.get('paid_amount', 0):.2f}",
                "未付金额", f"¥{total - data.get('paid_amount', 0):.2f}"
            )))
        else:
            rows.append(("field2", (
                "付款情况", data.get("payment_status", "—"),
                "合计", f"¥{total:.2f}",
                "", ""
            )))
        rows += [
            ("sep", None),
            # 商品表格
            ("table_hdr", ["商品名称", "型号", "单价", "合计", "付款情况"]),
            ("table_row", [
                self.product["name"],
                self.product.get("model", "—"),
                f"¥{data['price']:.2f}",
                f"¥{total:.2f}",
                data.get("payment_status", "—"),
            ]),
            ("sep", None),
            ("thanks", "谢谢惠顾！"),
        ]
        return rows

    def _print_lines(self, printer, lines):

        painter = QPainter()
        if not painter.begin(printer):
            return

        font_body = QFont("Microsoft YaHei", 9)
        font_title = QFont("Microsoft YaHei", 14)
        painter.setFont(font_body)
        fm = painter.fontMetrics()
        line_h = fm.descent() + fm.ascent() + 5
        page_w = int(printer.pageRect(QPrinter.Unit.Point).width())
        page_h = int(printer.pageRect(QPrinter.Unit.Point).height())
        left = 80
        right = 60
        center_x = page_w / 2
        total_content = page_w - left - right
        col1_w = 90
        col2_w = (total_content - col1_w) / 3

        y = 0.0

        def new_page():
            nonlocal y
            painter.end()
            if not printer.newPage():
                return False
            y = 0.0
            return True

        # ── Logo ──
        logo_path = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                                "resources", "icons", "logo.png")
        logo = QPixmap(logo_path)
        if not logo.isNull():
            max_logo_w = 180
            scale = min(1.0, max_logo_w / logo.width())
            logo_w = int(logo.width() * scale)
            logo_h = int(logo.height() * scale)
            logo_x = int((page_w - logo_w) / 2)
            painter.drawPixmap(logo_x, 8, logo_w, logo_h, logo)
            y = 10 + logo_h + line_h * 1.2
        else:
            y = 55.0

        # ── Content lines ──
        for kind, data in lines:
            # Check if we need a new page before drawing this line
            if y + line_h > page_h - 40:
                if not new_page():
                    return

            if kind == "title":
                painter.setFont(font_title)
                fw = fm.horizontalAdvance(data)
                x = int(center_x - fw / 2)
                painter.drawText(x, int(y + fm.ascent()), data)
                painter.setFont(font_body)
                y += line_h * 1.8
            elif kind == "sep":
                painter.drawLine(left, int(y + 2), page_w - right, int(y + 2))
                y += line_h / 2
            elif kind == "field2":
                pairs = [(data[i], data[i + 1]) for i in range(0, 6, 2)]
                x_positions = [left + col1_w,
                               left + col1_w + col2_w,
                               left + col1_w + col2_w * 2]
                for idx, (lbl, val) in enumerate(pairs):
                    if not lbl and not val:
                        continue
                    x = int(x_positions[idx])
                    painter.drawText(x, int(y + fm.ascent()), lbl + ": " + str(val))
                y += line_h
            elif kind == "table_hdr":
                painter.drawLine(left, int(y + 2), page_w - right, int(y + 2))
                y += 3
                cols = [("商品名称", 0.35), ("型号", 0.20),
                        ("单价", 0.15), ("合计", 0.15), ("付款情况", 0.20)]
                tbl_w = page_w - left - right
                x = left + 4
                for col_name, col_ratio in cols:
                    cw = int(tbl_w * col_ratio)
                    painter.drawText(x, int(y + fm.ascent()), col_name)
                    x += cw
                y += line_h
                painter.drawLine(left, int(y + 2), page_w - right, int(y + 2))
                y += line_h / 2
            elif kind == "table_row":
                cols = [("商品名称", 0.35), ("型号", 0.20),
                        ("单价", 0.15), ("合计", 0.15), ("付款情况", 0.20)]
                tbl_w = page_w - left - right
                x = left + 4
                for idx, val in enumerate(data):
                    col_name, col_ratio = cols[idx]
                    cw = int(tbl_w * col_ratio)
                    painter.drawText(x, int(y + fm.ascent()), str(val))
                    x += cw
                y += line_h
            elif kind == "thanks":
                y += line_h / 2
                painter.drawLine(left, int(y + 2), page_w - right, int(y + 2))
                y += line_h
                fw = fm.horizontalAdvance(data)
                x = int(center_x - fw / 2)
                painter.drawText(x, int(y + fm.ascent()), data)
                y += line_h

        # ── Footer: phone + address (always on fresh page if needed) ──
        footer_height = line_h * 4
        if y + footer_height > page_h:
            if not new_page():
                return

        y += line_h / 2
        painter.drawLine(left, int(y + 2), page_w - right, int(y + 2))
        y += line_h

        phone_icon_path = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                                       "resources", "icons", "tray_icon.png")
        phone_icon = QPixmap(phone_icon_path)

        if not phone_icon.isNull():
            icon_h = int(line_h * 0.9)
            icon_w = int(phone_icon.width() * icon_h / phone_icon.height())
            painter.drawPixmap(int(left + 8), int(y + fm.ascent() - icon_h), icon_w, icon_h, phone_icon)
            painter.drawText(int(left + 8 + icon_w + 6), int(y + fm.ascent()), "电话: 18697706599 / 13584206088")
        else:
            painter.drawText(int(left + 8), int(y + fm.ascent()), "电话: 18697706599 / 13584206088")
        y += line_h

        painter.drawText(int(left + 8), int(y + fm.ascent()),
                         "一店: 河南省信阳市潢川县106国道与312国道交叉口往东500米路北利家福瓷砖")
        y += line_h

        painter.drawText(int(left + 8), int(y + fm.ascent()),
                         "二店: 河南省信阳市固始县五里村312国道边")

        painter.end()

class SellMultipleDialog(QDialog):
    """批量 / 单品 销货/进货 弹窗。

    单品模式:传 product=dict(某一行的商品字典)
    批量模式:传 default_category=某分类字符串;弹窗顶部有分类下拉,切换会重新加载商品列表
    """
    def __init__(self, is_admin, current_user, trans_type="sell",
                 *, product=None, default_category=None):
        super().__init__()
        self.is_admin = is_admin
        self.current_user = current_user
        self.trans_type = trans_type
        self.is_single = product is not None
        # 单品模式:self.products 是字典;批量模式:self.products 是当前分类的商品列表
        self.products = product if self.is_single else []
        self.default_category = default_category or (CATEGORIES[0] if CATEGORIES else "")
        self.selected = []
        # 跨分类购物车:product_id -> qty(切分类时保留,合并打印到一张小票)
        if not self.is_single:
            self.cart = {}
            # 一次性加载全商品字典,用于从 cart 反查 product 详情(库存/单价)
            self._all_products_dict = {p["id"]: p for p in get_all_products()}
        self.init_ui()

    def init_ui(self):
        title = "进货" if self.trans_type == "buy" else "销货"
        self.setWindowTitle(title)
        # 水平居中 + 垂直居中(高度超出屏幕时靠顶部),基于当前屏幕可用区域计算
        if self.is_single:
            win_w, win_h = 700, 520
            self.setMinimumSize(620, 460)
        else:
            win_w, win_h = 800, 640
            self.setMinimumSize(720, 560)
        self.setModal(True)

        layout = QVBoxLayout()
        layout.setSpacing(10)

        if self.is_single:
            # ---------- Single product mode ----------
            p = self.products
            info = QLabel(f"商品: {p['name']}  型号: {p.get('model','—')}  库存: {p['stock']}  单价: ¥{p['price']:.2f}")
            info.setStyleSheet("color:#374151; font-size:13px; padding:8px 10px; background:#f8fafc; border-radius:4px;")
            layout.addWidget(info)

            g = QGridLayout()
            g.setHorizontalSpacing(10)
            g.addWidget(QLabel("销售数量:"), 0, 0)
            self.qty_spin = QSpinBox()
            self.qty_spin.setRange(1, 999999)
            self.qty_spin.setValue(1)
            self.qty_spin.valueChanged.connect(self._update_summary)
            g.addWidget(self.qty_spin, 0, 1)
            g.addWidget(QLabel("单价:"), 0, 2)
            self.price_spin = QDoubleSpinBox()
            self.price_spin.setRange(0, 99999999)
            self.price_spin.setValue(p["price"])
            self.price_spin.setDecimals(2)
            g.addWidget(self.price_spin, 0, 3)
            layout.addLayout(g)

            self.total_lbl = QLabel("总金额: ¥0.00")
            self.total_lbl.setStyleSheet("font-size:14px; font-weight:600; color:#dc2626;")
            layout.addWidget(self.total_lbl)
        else:
            # ---------- Batch mode ----------
            # 分类下拉框:决定表格里展示哪个分类的商品。
            # 切换分类会清空数量并重新加载表格行。
            cat_row = QHBoxLayout()
            cat_row.setSpacing(8)
            cat_row.addWidget(QLabel("商品类型:"))
            self.cat_combo = QComboBox()
            self.cat_combo.addItems(CATEGORIES)
            # 默认分类(由调用方从当前 Tab 传过来)
            if self.default_category in CATEGORIES:
                self.cat_combo.setCurrentText(self.default_category)
            self.cat_combo.setFixedHeight(30)
            self.cat_combo.setMinimumWidth(180)
            self.cat_combo.currentIndexChanged.connect(self._on_category_changed)
            cat_row.addWidget(self.cat_combo)
            cat_row.addStretch()
            layout.addLayout(cat_row)

            self.cat_count_label = QLabel("")
            self.cat_count_label.setStyleSheet("color:#6b7280; font-size:12px;")
            cat_row.addWidget(self.cat_count_label)

            # 模糊搜索:按名称/型号 过滤行(setRowHidden 不动 cell widget,数量不丢)
            self.search_input = QLineEdit()
            self.search_input.setPlaceholderText("🔍 搜索: 名称 / 型号")
            self.search_input.setClearButtonEnabled(True)
            self.search_input.textChanged.connect(self._filter_batch_rows)
            layout.addWidget(self.search_input)

            self.table = QTableWidget()
            self.table.setColumnCount(5)
            self.table.setHorizontalHeaderLabels(["商品名称", "型号", "单价", "库存", "销售数量"])
            self.table.setColumnWidth(0, 200)
            self.table.setColumnWidth(1, 120)
            self.table.setColumnWidth(2, 80)
            self.table.setColumnWidth(3, 60)
            self.table.setColumnWidth(4, 100)
            # 名称列随窗口自动拉伸,保证窗口变大时能看全商品名称;其他列保持固定宽度
            header = self.table.horizontalHeader()
            header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
            header.setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
            header.setSectionResizeMode(2, QHeaderView.ResizeMode.Interactive)
            header.setSectionResizeMode(3, QHeaderView.ResizeMode.Interactive)
            header.setSectionResizeMode(4, QHeaderView.ResizeMode.Interactive)
            layout.addWidget(self.table)

            self.summary = QLabel("已选 0 种，总数量 0，总金额 ¥0.00")
            self.summary.setStyleSheet("font-size:13px; font-weight:600; padding:6px 10px; background:#f8fafc; border-radius:4px; color:#1f2937;")
            layout.addWidget(self.summary)

            # 首次加载默认分类的商品
            self._load_batch_rows(self.cat_combo.currentText())

        # ---------- Payment / Sale No (sell only) ----------
        if self.trans_type == "sell":
            self.sale_no = f"ST{datetime.now().strftime('%Y%m%d%H%M%S')}"
            pg = QGridLayout()
            pg.setHorizontalSpacing(8)
            pg.addWidget(QLabel("销售编号:"), 0, 0)
            self.sale_no_val = QLabel(self.sale_no)
            self.sale_no_val.setStyleSheet("color:#1e40af; font-weight:600; font-size:13px;")
            pg.addWidget(self.sale_no_val, 0, 1)
            pg.addWidget(QLabel("付款情况:"), 0, 2)
            self.pay_combo = QComboBox()
            self.pay_combo.addItems(["付全款", "未付款", "部分付款"])
            self.pay_combo.currentIndexChanged.connect(self._on_pay_changed)
            pg.addWidget(self.pay_combo, 0, 3)
            pg.addWidget(QLabel("实付金额:"), 1, 0)
            self.paid_spin = QDoubleSpinBox()
            self.paid_spin.setRange(0, 99999999)
            self.paid_spin.setDecimals(2)
            self.paid_spin.setButtonSymbols(QDoubleSpinBox.ButtonSymbols.NoButtons)
            self.paid_spin.setVisible(False)
            pg.addWidget(self.paid_spin, 1, 1)
            pg.addWidget(QLabel("客户姓名:"), 2, 0)
            self.cname_input = QLineEdit()
            self.cname_input.setPlaceholderText("客户姓名")
            pg.addWidget(self.cname_input, 2, 1)
            pg.addWidget(QLabel("电话:"), 2, 2)
            self.cphone_input = QLineEdit()
            self.cphone_input.setPlaceholderText("电话")
            pg.addWidget(self.cphone_input, 2, 3)
            pg.addWidget(QLabel("地址:"), 3, 0)
            self.caddr_input = QLineEdit()
            self.caddr_input.setPlaceholderText("地址")
            pg.addWidget(self.caddr_input, 3, 1, 1, 3)
            layout.addLayout(pg)
        else:
            # ---------- Supplier info (buy only) ----------
            pg = QGridLayout()
            pg.addWidget(QLabel("供货商:"))
            self.supplier_input = QLineEdit()
            self.supplier_input.setPlaceholderText("供货商名称")
            pg.addWidget(self.supplier_input, 0, 1)
            pg.addWidget(QLabel("电话:"))
            self.supplier_phone_input = QLineEdit()
            self.supplier_phone_input.setPlaceholderText("电话")
            pg.addWidget(self.supplier_phone_input, 0, 3)
            layout.addLayout(pg)

        # 弹性空间:把按钮推到 dialog 底部(配合 addStretch(1) 让内容撑开)
        layout.addStretch(1)

        # ---------- Buttons ----------
        btns = QHBoxLayout()
        btns.addStretch()
        ok_btn = QPushButton("确定")
        ok_btn.setFixedSize(80, 34)
        ok_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        ok_btn.clicked.connect(self._on_ok)
        primary_button(ok_btn)
        cancel_btn = QPushButton("取消")
        cancel_btn.setFixedSize(80, 34)
        cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel_btn.clicked.connect(self.reject)
        btns.addWidget(ok_btn)
        btns.addWidget(cancel_btn)
        layout.addLayout(btns)

        self.setLayout(layout)
        self._update_summary()
        # showEvent 钩子:每次显示时强制居中(应对 Qt 窗口管理器在 show 时重置位置)
        install_center_on_show(self, win_w, win_h)

    def _update_summary(self):
        if self.is_single:
            qty = self.qty_spin.value()
            price = self.price_spin.value()
            total = qty * price
            self.total_lbl.setText(f"总金额: ¥{total:,.2f}")
        else:
            # 批量模式:从跨分类 cart 汇总(切分类后,其他分类的 qty 不丢)
            self._sync_cart_from_table()
            total_qty = sum(self.cart.values())
            total_amount = 0.0
            for pid, qty in self.cart.items():
                p = self._product_by_id(pid)
                if p:
                    total_amount += qty * p["price"]
            self.summary.setText(
                f"已选 {len(self.cart)} 种，总数量 {total_qty}，总金额 ¥{total_amount:,.2f}"
            )

    def _sync_cart_from_table(self):
        """把当前可见表格的 qty 同步到 cart(切分类前调用,保证不丢)。"""
        if self.is_single or not hasattr(self, "table"):
            return
        for i, p in enumerate(self.products):
            spin = self.table.cellWidget(i, 4)
            if spin is None:
                continue
            qty = spin.value()
            if qty > 0:
                self.cart[p["id"]] = qty
            else:
                self.cart.pop(p["id"], None)

    def _on_spin_changed(self, pid):
        """单个 spin 变化时,同步 cart 中对应 pid 的 qty,并刷新汇总。"""
        if self.is_single:
            return
        for i, p in enumerate(self.products):
            if p["id"] == pid:
                spin = self.table.cellWidget(i, 4)
                if spin:
                    qty = spin.value()
                    if qty > 0:
                        self.cart[pid] = qty
                    else:
                        self.cart.pop(pid, None)
                break
        self._update_summary()

    def _product_by_id(self, pid):
        """按 id 查 product:优先当前可见 products,再退到全商品字典。"""
        for p in self.products:
            if p["id"] == pid:
                return p
        return self._all_products_dict.get(pid)

    def _on_category_changed(self, idx):
        """分类下拉切换时:重新加载该分类下的商品,清空销售数量 spin。"""
        cat = self.cat_combo.currentText()
        self._load_batch_rows(cat)

    def _load_batch_rows(self, category):
        """按 category 取商品,重建表格行。
        切分类前先同步当前表格 qty 到 cart(避免切走就丢);新分类加载后从 cart 恢复。
        """
        # 1) 把当前可见表格的 qty 同步进 cart(切分类前先备份)
        self._sync_cart_from_table()

        # 2) 加载新分类商品
        self.products = get_products_by_category(category)
        # 同步进全商品字典(以备 cart 中存在其他分类的 id 查不到)
        for p in self.products:
            self._all_products_dict[p["id"]] = p

        # 3) 重建表格行
        self.table.setRowCount(len(self.products))
        for i, p in enumerate(self.products):
            self.table.setItem(i, 0, QTableWidgetItem(p["name"]))
            self.table.item(i, 0).setFlags(self.table.item(i, 0).flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(i, 1, QTableWidgetItem(p.get("model", "—")))
            self.table.item(i, 1).setFlags(self.table.item(i, 1).flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(i, 2, QTableWidgetItem(f"¥{p['price']:.2f}"))
            self.table.item(i, 2).setFlags(self.table.item(i, 2).flags() & ~Qt.ItemFlag.ItemIsEditable)
            stock = p.get("stock", "")
            self.table.setItem(i, 3, QTableWidgetItem(str(stock) if stock != "" else "—"))
            self.table.item(i, 3).setFlags(self.table.item(i, 3).flags() & ~Qt.ItemFlag.ItemIsEditable)
            spin = QSpinBox()
            spin.setRange(0, 999999)
            spin.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
            # 用 pid 闭包锁定本次回调,避免 i 越界
            spin.valueChanged.connect(lambda _v, pid=p["id"]: self._on_spin_changed(pid))
            self.table.setCellWidget(i, 4, spin)
            # 4) 若 cart 已有该 pid 的 qty,恢复显示(切回来不丢)
            if p["id"] in self.cart:
                spin.setValue(self.cart[p["id"]])
        # 5) 刷新汇总(从 cart 计算,跨分类累加)
        self._update_summary()
        if hasattr(self, "cat_count_label"):
            self.cat_count_label.setText(f"共 {len(self.products)} 种商品")
        # 应用当前搜索关键字(切换后搜索条件保留)
        self._filter_batch_rows(self.search_input.text() if hasattr(self, "search_input") else "")

    def _filter_batch_rows(self, text):
        """按名称/型号子串匹配,隐藏不匹配的行。
        用 setRowHidden 而不是重建表格,这样 cell widget(QSpinBox 销售数量) 不会丢。
        已选数量/总金额由 _update_summary 遍历全部行计算,不受影响。
        """
        if not hasattr(self, "table"):
            return
        kw = text.strip().lower()
        for i, p in enumerate(self.products):
            if not kw:
                self.table.setRowHidden(i, False)
                continue
            name = (p.get("name") or "").lower()
            model = (p.get("model") or "").lower()
            self.table.setRowHidden(i, not (kw in name or kw in model))

    def _on_pay_changed(self, idx):
        is_partial = self.pay_combo.currentText() == "部分付款"
        self.paid_spin.setVisible(is_partial)

    def _on_ok(self):
        if self.is_single:
            qty = self.qty_spin.value()
            if qty <= 0:
                QMessageBox.warning(self, "提示", "请输入销售数量")
                return
            p = self.products
            if self.trans_type == "sell" and p["stock"] < qty:
                QMessageBox.warning(self, "库存不足", f"「{p['name']}」库存仅剩{p['stock']}")
                return
            if self.trans_type == "sell" and not self.cname_input.text().strip():
                QMessageBox.warning(self, "提示", "请输入客户姓名")
                return
            self.selected = [{"product": p, "quantity": qty, "price": self.price_spin.value()}]
        else:
            # 先把当前可见表格的 qty 同步进 cart(取最后一段)
            self._sync_cart_from_table()
            # 从 cart 构建 selected(跨分类合并)
            self.selected = []
            for pid, qty in self.cart.items():
                if qty <= 0:
                    continue
                p = self._product_by_id(pid)
                if p is None:
                    continue
                if self.trans_type == "sell" and p["stock"] < qty:
                    QMessageBox.warning(self, "库存不足", f"「{p['name']}」库存仅剩{p['stock']}")
                    self.selected = []
                    return
                self.selected.append({"product": p, "quantity": qty})
            if not self.selected:
                QMessageBox.warning(self, "提示", "请至少选择一种商品")
                return
            if self.trans_type == "sell" and not self.cname_input.text().strip():
                QMessageBox.warning(self, "提示", "请输入客户姓名")
                return
        self.accept()

    def get_selected(self):
        return self.selected

    def get_customer(self):
        if self.trans_type == "sell":
            # 按选中商品计算总额(跨分类合并)
            total = sum(item["quantity"] * item["product"]["price"] for item in self.selected)
            payment = self.pay_combo.currentText()
            # 付款金额按状态自动决定:付全款=总额,未付款=0,部分付款=用户实际输入
            if payment == "付全款":
                paid = total
            elif payment == "未付款":
                paid = 0
            else:
                paid = self.paid_spin.value()
            return {
                "name": self.cname_input.text().strip(),
                "phone": self.cphone_input.text().strip(),
                "address": self.caddr_input.text().strip(),
                "payment_status": payment,
                "paid_amount": paid,
                "sale_no": self.sale_no,
            }
        else:
            return {
                "supplier": self.supplier_input.text().strip(),
                "phone": self.supplier_phone_input.text().strip(),
            }

    # ----- Print -----
    # 模板按项目根目录下 销售打印.jpg 设计:
    #   头部:[Logo] [退货说明]              [【商品销货单】]
    #   分隔线
    #   双列信息区(左:客户/电话/日期时间/付款情况/未付金额  右:销售编号/地址/摘要/实付金额)
    #   商品表(5列带边框)
    #   居中"谢谢惠顾!"
    #   分隔线
    #   页脚(电话 / 一店 / 二店)
    def _get_logo_url(self):
        """返回 logo 文件的 file:/// URL。兼容 PyInstaller 打包路径,找不到返回空串。"""
        import sys
        if getattr(sys, "frozen", False):
            base = sys._MEIPASS
        else:
            base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        path = os.path.join(base, "resources", "icons", "logo.png")
        if not os.path.exists(path):
            return ""
        return "file:///" + path.replace("\\", "/")

    def _build_print_html(self, items, customer, now_str):
        """按 销售打印.jpg 模板生成销货单 HTML。"""
        total = sum(item["quantity"] * item["product"]["price"] for item in items)
        pay_status = customer.get("payment_status", "付全款")
        paid = float(customer.get("paid_amount", 0) or 0)

        # 付款状态决定金额展示
        if pay_status == "付全款":
            paid = total
            unpaid = 0.0
            show_paid, show_unpaid = True, False
        elif pay_status == "未付款":
            paid = 0.0
            unpaid = total
            show_paid, show_unpaid = False, True
        else:  # 部分付款
            unpaid = max(0.0, total - paid)
            show_paid, show_unpaid = True, True

        left_fields = [
            ("客户", customer.get("name") or "—"),
            ("电话", customer.get("phone") or "—"),
            ("日期时间", now_str),
            ("付款情况", pay_status),
        ]
        if show_unpaid:
            left_fields.append(("未付金额", "¥{:.2f}".format(unpaid)))

        right_fields = [
            ("销售编号", customer.get("sale_no") or "—"),
            ("地址", customer.get("address") or "—"),
            ("摘要", ""),
        ]
        if show_paid:
            right_fields.append(("实付金额", "¥{:.2f}".format(paid)))

        def render_col(fields):
            return "".join(
                "<div class='info-row'><b>{}:</b> {}</div>".format(k, v)
                for k, v in fields
            )

        # 商品行 —— td 用内联 style 画边框(QTextDocument 对 class border 不稳)
        cell_style = "border:1pt solid black; padding:2.5pt 2pt; text-align:center;"
        item_rows_html = ""
        for item in items:
            p = item["product"]
            unit_price = p["price"]
            amount = item["quantity"] * unit_price
            item_rows_html += (
                "<tr>"
                "<td style='" + cell_style + "'>{name}</td>"
                "<td style='" + cell_style + "'>{model}</td>"
                "<td style='" + cell_style + "'>¥{price:.2f}</td>"
                "<td style='" + cell_style + "'>{qty}</td>"
                "<td style='" + cell_style + "'>¥{amount:.2f}</td>"
                "</tr>"
            ).format(
                name=p["name"],
                model=(p.get("model") or "—"),
                price=unit_price,
                qty=item["quantity"],
                amount=amount,
            )

        logo_url = self._get_logo_url()
        # logo 再缩一倍:36x36 → 18x18
        logo_html = "<img src='" + logo_url + "' width='18' height='18' />" if logo_url else ""

        # 用字符串拼接而非 .format(),避免 CSS 中的 { } 被当成占位符抛 KeyError。
        # body padding 控视觉留白(不能用 painter translate 控,QPainter 走设备像素)。
        css = (
            "<style>"
            # body 水平 padding 从 7mm 缩到 4mm:小票纸(58/80mm)上 7mm 太宽,
            # 长地址在右边界被裁;4mm 留点边距,同时给 footer margin-left 留出可见的右移空间。
            "  body { font-family: 'Microsoft YaHei'; font-size: 5pt; margin: 0; padding: 4mm 4mm; }"
            # 顶部:logo 在左、退货说明在右,排成一行(table 布局,QTextDocument 对 inline-block 支持不稳)
            "  .header-row { width: 100%; border-collapse: collapse; margin: 0 0 6pt 0; }"
            # logo 左 padding 8em(左移 8 个空格),右 padding 20pt 拉开与政策的间隔
            "  .logo-cell { width: 30pt; vertical-align: middle; padding: 0 20pt 0 8em; }"
            # policy 左 padding 4em → logo 与退货说明之间再增 4 个空格间隔
            "  .policy-cell { vertical-align: middle; padding: 0 0 0 4em; font-size: 4pt; color: #333; text-align: left; }"
            # 标题:12pt 居中加粗(用 p 而非 h1,避免 h1 默认大字号干扰)
            "  .title { font-size: 12pt; font-weight: bold; text-align: center; margin: 0 0 2pt 0; }"
            # 横线分隔(虚线)
            "  .divider { border: none; border-top: 0.6pt dashed black; margin: 3pt 0; }"
            # 双栏信息:100% 宽;第1列左边空 8em,第2列从中线再右移 6em
            "  .info { width: 100%; margin: 2pt 0; border-collapse: collapse; }"
            "  .info td { vertical-align: top; padding: 0 4pt; width: 50%; font-size: 6pt; }"
            "  .info td.lcol { padding-left: 8em; padding-right: 4pt; }"
            "  .info td.rcol { padding-left: 6em; }"
            "  .info-row { margin: 1pt 0; text-align: left; }"
            # 商品表:98% 宽,水平居中(用 HTML align="center",QTextDocument 不认 margin:auto 居中表)
            "  .main-table { width: 98%; border-collapse: collapse; table-layout: fixed; margin: 2pt 0 3pt 0; }"
            # 注:页脚三行(电话/一店/二店)已不在 HTML 路径里(改用 Qt API 插入),
            # 所以不再需要 .footer 类样式。
            "</style>"
        )

        # 顶部两行:logo + 退货说明 同行 / 标题独立一行
        # 标题用 <p>(不是 <h1>) + inline style,避免 QTextDocument 把 h1 默认字号盖掉 inline font-size
        top_html = (
            "<table class='header-row' cellspacing='0' cellpadding='0'>"
            "<tr>"
            "<td class='logo-cell'>" + logo_html + "</td>"
            "<td class='policy-cell'>退货说明:没有同批次同色号的不收,泡水、沾水的不收,破损的不收。</td>"
            "</tr>"
            "</table>"
            "<p class='title' style='font-size:12pt; font-weight:bold; text-align:center; margin:0 0 2pt 0;'>【商品销货单】</p>"
        )

        # 双栏信息(整张表 100% 宽,第1列 0~50% 撑满,第2列从中线开始)
        info_html = (
            "<table class='info'><tr>"
            "<td class='lcol'>" + render_col(left_fields) + "</td>"
            "<td class='rcol'>" + render_col(right_fields) + "</td>"
            "</tr></table>"
        )

        # 商品表 —— 边框用内联 style 直接写在每个 th/td 上。
        # 原因:QTextDocument 对 class 形式的 border CSS 支持不稳(多次验证不画),
        # 内联 style 走 Qt HTML parser 的另一条路径,边框能稳定画出来。
        main_table_html = (
            # align=center 居中,style='margin-left:4em' 让表格在居中基础上再往右移一点(QTextDocument 对 margin:auto 居中表支持不稳)
            "<table class='main-table' align='center' cellspacing='0' cellpadding='0' style='margin-left:4em;'>"
            "<tr>"
            "<th style='width:30%; border:1.5pt solid black; background-color:#d9d9d9; padding:3pt 2pt; text-align:center; font-weight:bold;'>商品名称</th>"
            "<th style='width:20%; border:1.5pt solid black; background-color:#d9d9d9; padding:3pt 2pt; text-align:center; font-weight:bold;'>型号</th>"
            "<th style='width:18%; border:1.5pt solid black; background-color:#d9d9d9; padding:3pt 2pt; text-align:center; font-weight:bold;'>单价</th>"
            "<th style='width:12%; border:1.5pt solid black; background-color:#d9d9d9; padding:3pt 2pt; text-align:center; font-weight:bold;'>数量</th>"
            "<th style='width:20%; border:1.5pt solid black; background-color:#d9d9d9; padding:3pt 2pt; text-align:center; font-weight:bold;'>合计</th>"
            "</tr>"
            + item_rows_html +
            "</table>"
        )

        footer_html = (
            # 占位符 —— 谢谢惠顾 + 底部电话/地址三行,都不再用 HTML 路径,
            # 在 _render_html 里全部用 QTextBlockFormat + cursor.insertText 原生 API 插入。
            # 原因:QTextDocument 的 HTML 解析器对 ☎(U+260E)处理不稳,
            # 电话行只打出"电话"两个字,图标和号码全没;原生 API 绕过这个问题。
            "[[THANKS_PLACEHOLDER]]"
        )

        # 整体:顶部三块 → 横线 → 双栏信息 → 横线 → 表格 → 谢谢惠顾 → 横线 → 页脚
        return (
            "<!DOCTYPE html><html><head><meta charset='utf-8'>"
            + css +
            "</head><body>"
            + top_html
            + "<hr class='divider' style='border:none; border-top:0.6pt dashed black; margin:3pt 0;' />"
            + info_html
            + "<hr class='divider' style='border:none; border-top:0.6pt dashed black; margin:3pt 0;' />"
            + "[[TABLE_PLACEHOLDER]]"
            + footer_html +
            "</body></html>"
        ), items

    def _render_html(self, printer, parts):
        """把模板渲染到 printer。

        关键点(踩过三次坑才摸清):
        1) QPainter.begin(printer) 后,默认 1 单位 = 1 device pixel(1200 DPI)。
        2) QTextDocument 按 point 排版,期望 painter 1 单位 = 1 point。
        3) drawContents 不会自动缩放!所以文档被画成 1/16.67 大小,挤在左上角。
        4) 解法:painter.setWindow(0, 0, page_w_pt, page_h_pt),让 Qt 自动算缩放。
        5) 视觉边距由 CSS body padding 控,不在 printer / painter 层做。
        6) QTextDocument 的 HTML 解析器对表格 CSS border 支持极差(各种试法都不画),
           所以商品表用 QTextTable 原生 API 构建,HTML 只负责非表格部分。
        """
        html, items = parts
        page_rect = printer.pageRect(QPrinter.Unit.Point)
        page_w = page_rect.width()
        page_h = page_rect.height()
        if page_w <= 0:
            page_w, page_h = 595, 842

        doc = QTextDocument()
        doc.setTextWidth(page_w)
        doc.setPageSize(QSizeF(page_w, page_h))

        cursor = QTextCursor(doc)

        # 1) 把 HTML 切成两段:placeholder 之前(含上半部分 + 表格前的横线) 和之后(页脚)
        head_html, _, tail_html = html.partition("[[TABLE_PLACEHOLDER]]")
        cursor.insertHtml(head_html)
        # 2) 用 QTextTable API 插入商品表(边框、背景、对齐由 Qt 原生 API 控)
        self._insert_product_table(cursor, items)
        # 3) 重置 cursor 到文档末尾,再插页脚(避免 cell cursor 位置错乱)
        cursor = QTextCursor(doc)
        cursor.movePosition(QTextCursor.MoveOperation.End)

        # 3.5) 谢谢惠顾 + 底部 footer:用 Qt 原生 API 逐段插入,完全绕开 HTML/CSS 解析。
        #      之前 footer 三行走 insertHtml + ☎ 字符,QTextDocument 的 HTML 解析器
        #      对 ☎(U+260E)处理不稳——电话行只打出"电话"两个字,图标和号码消失。
        #      改成 cursor.insertBlock + cursor.insertText,和"谢谢惠顾"、商品表
        #      cell 同一套机制,绝对稳。
        if "[[THANKS_PLACEHOLDER]]" in tail_html:
            pre_html, _, _ = tail_html.partition("[[THANKS_PLACEHOLDER]]")
            cursor.insertHtml(pre_html)

            # ① 谢谢惠顾:居中 + 8pt 加粗
            bf_thanks = QTextBlockFormat()
            bf_thanks.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            cf_thanks = QTextCharFormat()
            cf_thanks.setFont(QFont("Microsoft YaHei", 8, QFont.Weight.Bold))
            cursor.insertBlock(bf_thanks)
            cursor.insertText("谢谢惠顾!", cf_thanks)

            # ② 强制结束 centered block,否则下面 footer block 会被合并进来
            cursor.insertBlock(QTextBlockFormat())

            # ③ footer 三行:逐行用 Qt API 插入。
            #    block 左 margin 33pt ≈ 11.6mm,推图标(☎/★)进可打印区。
            #    font 6pt 微软雅黑。
            footer_lines = [
                "☎ 电话: 18697706599 / 13584206088",
                "★ 一店: 河南省信阳市潢川县106国道与312国道交叉口往东500米路北利家福瓷砖",
                "★ 二店: 河南省信阳市固始县五里村312国道边",
            ]
            bf_footer = QTextBlockFormat()
            bf_footer.setAlignment(Qt.AlignmentFlag.AlignLeft)
            bf_footer.setLeftMargin(33)   # ≈ 4em(8pt × 4)≈ 11.6mm,把 ☎/★ 推进可打印区
            cf_footer = QTextCharFormat()
            cf_footer.setFont(QFont("Microsoft YaHei", 6))
            for line in footer_lines:
                cursor.insertBlock(bf_footer)
                cursor.insertText(line, cf_footer)
        else:
            cursor.insertHtml(tail_html)

        painter = QPainter()
        if not painter.begin(printer):
            return
        try:
            painter.setWindow(0, 0, int(page_w), int(page_h))
            painter.translate(-page_rect.x(), -page_rect.y())
            doc.drawContents(painter)
        finally:
            painter.end()

    def _insert_product_table(self, cursor, items):
        """用 QTextTable + QTextTableFormat 构建商品表(绕开 QTextDocument CSS border 失效)。

        关键:不用 cursor.movePosition(NextCell) 跨 cell 写(那会让 cursor 跳到不可预期位置),
        而是每个 cell 独立用 cell.firstCursorPosition() 拿 cursor 写,稳定可靠。
        """
        from PyQt6.QtGui import (
            QTextTableFormat, QTextTableCellFormat, QTextLength, QTextCharFormat,
            QTextBlockFormat, QTextFrameFormat, QBrush, QColor,
        )
        from PyQt6.QtCore import Qt
        n_cols = 5
        n_rows = 1 + len(items)
        border_brush = QBrush(QColor("black"))

        # 表格级格式
        tf = QTextTableFormat()
        tf.setBorder(1.5)
        tf.setBorderBrush(border_brush)
        tf.setBorderStyle(QTextFrameFormat.BorderStyle.BorderStyle_Solid)
        tf.setCellSpacing(0)
        tf.setCellPadding(3)
        # 宽度从 98% 降到 90%(原来 98% 居中后两侧只剩 1% 看不见),配合 AlignHCenter 让居中肉眼可见
        # 再 setLeftMargin(20) 在居中基础上再往右偏 20pt
        tf.setWidth(QTextLength(QTextLength.Type.PercentageLength, 90))
        tf.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        tf.setLeftMargin(20)
        col_widths = [30, 20, 18, 12, 20]
        tf.setColumnWidthConstraints(
            [QTextLength(QTextLength.Type.PercentageLength, w) for w in col_widths]
        )

        table = cursor.insertTable(n_rows, n_cols, tf)

        def write_cell(cell, text, *, bold=False, bg=None, border_w=1, pad=2.5, font_pt=6):
            """设 cell 格式(背景/边框) + 居中 block + 写文字(可选加粗 + 字号)。"""
            tcf = QTextTableCellFormat()
            if bg:
                tcf.setBackground(QColor(bg))
            tcf.setBorder(border_w)
            tcf.setBorderBrush(border_brush)
            tcf.setBorderStyle(QTextFrameFormat.BorderStyle.BorderStyle_Solid)
            tcf.setPadding(pad)
            cell.setFormat(tcf)
            cc = cell.firstCursorPosition()
            # 显式设字号(避免继承 body 的小号字)
            cf = QTextCharFormat()
            if bold:
                cf.setFontWeight(700)
            if font_pt:
                from PyQt6.QtGui import QFont
                f = QFont("Microsoft YaHei")
                f.setPointSize(font_pt)
                cf.setFont(f)
            cc.insertText(text, cf)
            # 写完后再改 block 对齐(作用在已有 block 上,不会创建新 block)
            cc2 = cell.firstCursorPosition()
            bf = QTextBlockFormat()
            bf.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            cc2.setBlockFormat(bf)

        # 表头:灰底,加粗,1.5pt 边框
        for c, h in enumerate(["商品名称", "型号", "单价", "数量", "合计"]):
            write_cell(table.cellAt(0, c), h, bold=True, bg="#d9d9d9", border_w=1.5, pad=3)

        # 数据行:白底,普通字,1pt 边框
        for r, item in enumerate(items, 1):
            p = item["product"]
            unit_price = p["price"]
            amount = item["quantity"] * unit_price
            values = [
                p["name"],
                p.get("model") or "—",
                "¥{:.2f}".format(unit_price),
                str(item["quantity"]),
                "¥{:.2f}".format(amount),
            ]
            for c, v in enumerate(values):
                write_cell(table.cellAt(r, c), v, bold=False, border_w=1, pad=2.5)

    def do_print(self, items, customer):
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        dlg = QPrintDialog(printer)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                self._render_html(printer, self._build_print_html(items, customer, now_str))
            except Exception as e:
                QMessageBox.warning(self, "打印失败", f"打印时出错:\n{e}")
            else:
                QMessageBox.information(self, "完成", "销货已完成！")
        else:
            QMessageBox.information(self, "完成", "销货已保存（打印已取消）。")
        self.accept()

class RecordDialog(QDialog):
    def __init__(self, product, is_admin):
        super().__init__()
        self.product = product
        self.is_admin = is_admin
        # 分页状态 + 缓存当前过滤结果(切 tab 时不重新查 DB)
        self.current_page = 0
        self.per_page = 20
        self.records_buy = []
        self.records_sell = []
        self.init_ui()

    def init_ui(self):
        try:
            self._init_ui_inner()
        except Exception as e:
            import traceback
            QMessageBox.critical(self, "错误", f"加载记录弹窗失败:\n{e}\n\n{traceback.format_exc()}")

    def _init_ui_inner(self):
        self.setWindowTitle(f"操作记录 - {self.product['name']}")
        self.setFixedSize(1100, 600)
        self.setModal(True)

        layout = QVBoxLayout()
        layout.setSpacing(10)

        # 筛选栏（两行）
        filter_box = QVBoxLayout()
        filter_box.setSpacing(6)

        # 第一行：类型 + 产品/型号/客户
        row1 = QHBoxLayout()
        row1.addWidget(QLabel("类型:"))
        self.type_combo = QComboBox()
        self.type_combo.addItems(["全部", "进货", "销货"])
        self.type_combo.setFixedWidth(90)
        row1.addWidget(self.type_combo)
        row1.addSpacing(8)

        self.f_product_name = QLineEdit()
        self.f_product_name.setPlaceholderText("产品名称")
        self.f_product_name.setFixedWidth(100)
        row1.addWidget(QLabel("产品:"))
        row1.addWidget(self.f_product_name)

        self.f_model = QLineEdit()
        self.f_model.setPlaceholderText("型号")
        self.f_model.setFixedWidth(80)
        row1.addWidget(QLabel("型号:"))
        row1.addWidget(self.f_model)

        self.f_customer = QLineEdit()
        self.f_customer.setPlaceholderText("客户姓名")
        self.f_customer.setFixedWidth(90)
        row1.addWidget(QLabel("客户:"))
        row1.addWidget(self.f_customer)

        search_btn = QPushButton("筛选")
        search_btn.setFixedWidth(70)
        search_btn.clicked.connect(self.load_records)
        row1.addWidget(search_btn)
        row1.addStretch()
        filter_box.addLayout(row1)

        # 第二行：住址/电话/付款 + 统计
        row2 = QHBoxLayout()
        self.f_address = QLineEdit()
        self.f_address.setPlaceholderText("住址")
        self.f_address.setFixedWidth(100)
        row2.addWidget(QLabel("住址:"))
        row2.addWidget(self.f_address)

        self.f_phone = QLineEdit()
        self.f_phone.setPlaceholderText("电话")
        self.f_phone.setFixedWidth(110)
        row2.addWidget(QLabel("电话:"))
        row2.addWidget(self.f_phone)

        self.f_payment = QComboBox()
        self.f_payment.addItems(["全部", "付全款", "未付款", "部分付款"])
        self.f_payment.setFixedWidth(90)
        row2.addWidget(QLabel("付款:"))
        row2.addWidget(self.f_payment)

        self.summary_label = QLabel()
        self.summary_label.setStyleSheet("color:#1f2937; font-weight:600; font-size:12px;")
        row2.addWidget(self.summary_label)
        row2.addStretch()
        filter_box.addLayout(row2)

        # 第三行:日期范围(默认一年内) + 全局查询 + 重置
        row3 = QHBoxLayout()
        row3.addWidget(QLabel("起始日期:"))
        self.date_from = DateLineEdit(QDate.currentDate().addYears(-1))
        self.date_from.setMinimumWidth(170)
        row3.addWidget(self.date_from)
        row3.addSpacing(8)
        row3.addWidget(QLabel("结束日期:"))
        self.date_to = DateLineEdit(QDate.currentDate())
        self.date_to.setMinimumWidth(170)
        row3.addWidget(self.date_to)
        row3.addSpacing(8)

        global_query_btn = QPushButton("全局查询")
        global_query_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        global_query_btn.clicked.connect(self._open_global_query)
        row3.addWidget(global_query_btn)

        reset_btn = QPushButton("重置")
        reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        reset_btn.clicked.connect(self._reset_filter)
        row3.addWidget(reset_btn)
        row3.addStretch()
        filter_box.addLayout(row3)

        layout.addLayout(filter_box)

        # Tab：销货 / 进货
        self.tabs = QTabWidget()
        self.buy_table = self._make_table()
        self.sell_table = self._make_table()
        self.tabs.addTab(self.sell_table, "销货记录")
        self.tabs.addTab(self.buy_table, "进货记录")
        # 切 tab 时刷新分页(每 tab 各自的分页状态)
        self.tabs.currentChanged.connect(lambda _idx: self._render_current_page())
        layout.addWidget(self.tabs, 1)  # stretch=1 让 tabs 撑满中间区,推按钮到底部

        # 底部按钮栏:打印 + 导出Excel + 分页
        # 按钮缩小(覆盖全局 padding 5px 14px + 设窄 fixedWidth),保证整行完整显示不被裁剪
        _small_btn_qss = (
            "QPushButton { padding: 2px 6px; font-size: 12px; }"
            "QPushButton:hover { padding: 2px 6px; font-size: 12px; }"
            "QPushButton:pressed { padding: 2px 6px; font-size: 12px; }"
        )
        btn_layout = QHBoxLayout()
        self.print_btn = QPushButton("打印(0)")
        self.print_btn.setFixedWidth(80)
        self.print_btn.setFixedHeight(26)
        self.print_btn.setStyleSheet(_small_btn_qss)
        self.print_btn.setEnabled(False)
        self.print_btn.clicked.connect(self._do_print_selected)
        self.export_btn = QPushButton("导出Excel(0)")
        self.export_btn.setFixedWidth(95)
        self.export_btn.setFixedHeight(26)
        self.export_btn.setStyleSheet(_small_btn_qss)
        self.export_btn.setEnabled(False)
        self.export_btn.clicked.connect(self._do_export_excel)
        btn_layout.addWidget(self.print_btn)
        btn_layout.addWidget(self.export_btn)
        btn_layout.addStretch()

        # 分页(右上角,显示当前 tab 的分页信息)
        btn_layout.addWidget(QLabel("每页"))
        self.page_size_combo = QComboBox()
        self.page_size_combo.addItems(["10", "20", "50", "100"])
        self.page_size_combo.setCurrentText(str(self.per_page))
        self.page_size_combo.setFixedWidth(55)
        self.page_size_combo.setFixedHeight(26)
        self.page_size_combo.currentIndexChanged.connect(
            lambda _i: self._on_page_size_changed(self.page_size_combo.currentText())
        )
        btn_layout.addWidget(self.page_size_combo)
        btn_layout.addWidget(QLabel("条"))
        self.prev_btn = QPushButton("上一页")
        self.prev_btn.setFixedWidth(60)
        self.prev_btn.setFixedHeight(26)
        self.prev_btn.setStyleSheet(_small_btn_qss)
        self.prev_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.prev_btn.clicked.connect(self._prev_page)
        btn_layout.addWidget(self.prev_btn)
        self.page_label = QLabel("第 1/1 页")
        self.page_label.setStyleSheet("padding: 0 6px; color: #6b7280; font-size: 12px;")
        btn_layout.addWidget(self.page_label)
        self.next_btn = QPushButton("下一页")
        self.next_btn.setFixedWidth(60)
        self.next_btn.setFixedHeight(26)
        self.next_btn.setStyleSheet(_small_btn_qss)
        self.next_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.next_btn.clicked.connect(self._next_page)
        btn_layout.addWidget(self.next_btn)
        layout.addLayout(btn_layout)

        self.setLayout(layout)
        self.load_records()
        # showEvent 钩子:每次显示时强制居中(应对 Qt 窗口管理器在 show 时重置位置)
        install_center_on_show(self, 1100, 600)

    def _make_table(self):
        tbl = QTableWidget()
        if self.is_admin:
            headers = ["☑", "ID", "产品", "型号", "数量", "单价", "金额", "客户姓名", "住址", "电话", "付款情况", "付款金额", "操作"]
            tbl.setColumnCount(13)
        else:
            headers = ["☑", "ID", "产品", "型号", "数量", "单价", "金额", "客户姓名", "住址", "电话", "付款情况", "付款金额"]
            tbl.setColumnCount(12)
        tbl.setHorizontalHeaderLabels(headers)
        tbl.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        tbl.setColumnWidth(0, 36)   # checkbox
        tbl.setColumnWidth(1, 40)   # ID
        tbl.setColumnWidth(2, 80)   # 产品
        tbl.setColumnWidth(3, 80)   # 型号
        tbl.setColumnWidth(4, 50)   # 数量
        tbl.setColumnWidth(5, 70)   # 单价
        tbl.setColumnWidth(6, 80)   # 金额
        tbl.setColumnWidth(7, 80)   # 客户姓名
        tbl.setColumnWidth(8, 100)  # 住址
        tbl.setColumnWidth(9, 100)  # 电话
        tbl.setColumnWidth(10, 80)  # 付款情况
        tbl.setColumnWidth(11, 80)  # 付款金额
        if self.is_admin:
            tbl.setColumnWidth(12, 100)  # 操作(2 个 38px 按钮 + 间距 + 左右各 10px 边距,分布合理)
        tbl.horizontalHeader().setStretchLastSection(False)
        tbl.horizontalHeader().setSectionsClickable(True)
        tbl.horizontalHeader().sectionClicked.connect(self._on_header_click)
        tbl.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        tbl.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        tbl.setAlternatingRowColors(True)
        tbl.verticalHeader().setDefaultSectionSize(38)
        return tbl

    def _on_header_click(self, col):
        tbl = self.tabs.currentWidget()
        if col != 0:
            return
        all_checked = all(
            tbl.cellWidget(r, 0) is not None and
            any(cb.checkState() == Qt.CheckState.Checked
                for cb in tbl.cellWidget(r, 0).findChildren(QCheckBox))
            for r in range(tbl.rowCount())
        )
        state = Qt.CheckState.Unchecked if all_checked else Qt.CheckState.Checked
        for r in range(tbl.rowCount()):
            w = tbl.cellWidget(r, 0)
            if w:
                for cb in w.findChildren(QCheckBox):
                    cb.setCheckState(state)
                    break

    def _do_print_selected(self):
        """打印选中的记录为正式报表(表格 + 表头 + 汇总 + 自动分页)。

        用 QTextDocument + HTML 渲染,避免 QPainter + pt_to_px 在
        printer.resolution() 异常时画到 0,0 导致 QPrintPreviewDialog 重绘崩溃。
        QTextDocument 由 Qt 内部处理 DPI / 分页 / 字体,稳定可靠。
        """
        tbl = self.tabs.currentWidget()
        rows = self._get_checked_rows(tbl)
        if not rows:
            return
        try:
            printer = QPrinter(QPrinter.PrinterMode.HighResolution)
            dlg = QPrintDialog(printer, self)
            dlg.setWindowTitle("打印操作记录")
            if dlg.exec() != QPrintDialog.DialogCode.Accepted:
                return
            self._print_report(printer, rows)
            QMessageBox.information(self, "完成", f"已发送 {len(rows)} 条记录到打印机")
        except Exception as e:
            import traceback
            QMessageBox.critical(self, "错误", f"打印失败:\n{e}\n{traceback.format_exc()}")

    def _print_report(self, printer, rows):
        """用 QTextDocument + QTextTable 原生 API 渲染报表。

        报表结构(自上而下):
          ① 标题(14pt 加粗,仅 "操作记录报表 - 商品名",不含汇总信息)
          ② 元信息(9pt 灰,日期范围 + 打印时间,不含汇总信息)
          ③ 数据表(95% 宽,水平居中,边框 + 列宽比例,表头 5pt / 数据 6pt)
          ④ 汇总(10pt 加粗,合计/总数量/总金额/已付,放在表格底部)

        关键点(踩过坑):
        1. PyQt6 没有 QTextDocument.print_(),改用 QPainter + drawContents。
        2. painter.setWindow(0, 0, page_w_pt, page_h_pt) 必须设:
           默认 1 单位 = 1 device pixel(1200 DPI),QTextDocument 按 pt 排版,
           不设 setWindow 内容会画成 1/16.67 缩在左上角(memory: feedback-qtextdocument-print-scaling)。
        3. 表格用 QTextTable 原生 API(QTextDocument 对 CSS class border 支持差,
           即使内联 style 也偶发不画)。原生 API 边框 100% 稳定。
        """
        doc = QTextDocument()
        page_rect = printer.pageRect(QPrinter.Unit.Point)
        page_w = page_rect.width()
        page_h = page_rect.height()
        if page_w <= 0:
            page_w, page_h = 595, 842  # A4 fallback
        doc.setTextWidth(page_w)
        doc.setPageSize(QSizeF(page_w, page_h))

        cursor = QTextCursor(doc)

        # ① 标题:水平居中 + 14pt 加粗
        title = f"操作记录报表 - {self.product['name']}"
        bf_title = QTextBlockFormat()
        bf_title.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        cf_title = QTextCharFormat()
        cf_title.setFont(QFont("Microsoft YaHei", 14, QFont.Weight.Bold))
        cursor.insertBlock(bf_title)
        cursor.insertText(title, cf_title)

        # ② 元信息:只显示日期范围 + 打印时间(居中,灰色)
        # 移除"共 X 条",与底部汇总重复;汇总信息全部移到表格底部展示
        range_text = (
            f"日期范围: {self.date_from.date_str()} ~ {self.date_to.date_str()}  |  "
            f"打印时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        )
        bf_meta = QTextBlockFormat()
        bf_meta.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        cf_meta = QTextCharFormat()
        cf_meta.setFont(QFont("Microsoft YaHei", 9))
        cf_meta.setForeground(QColor("#4b5563"))
        cursor.insertBlock(bf_meta)
        cursor.insertText(range_text, cf_meta)

        # ③ 数据表:用 QTextTable 原生 API(边框稳、列宽可控、居中)
        cursor.insertBlock(QTextBlockFormat())
        self._insert_report_table(cursor, rows)

        # ④ 汇总:与表格内容同字号(4pt),左缩进与表格左边对齐
        # 关键:_insert_report_table 返回时 cursor 停在 table 最后一个 cell 里,
        # 直接 insertBlock 会把汇总塞进 cell(看似合并到产品标题单元格)。
        # 必须重建 cursor 并 moveToEnd 跳到表格外,才能保证汇总在表格下方。
        # 同样的坑见 SellMultipleDialog._render_html 的注释 "避免 cell cursor 位置错乱"。
        cursor = QTextCursor(doc)
        cursor.movePosition(QTextCursor.MoveOperation.End)
        total_qty = sum(r["quantity"] for r in rows)
        total_amount = sum(r["quantity"] * r["price"] for r in rows)
        total_paid = sum(r.get("paid_amount") or 0 for r in rows)
        summary = (
            f"合计: {len(rows)} 条  |  总数量: {total_qty}  |  "
            f"总金额: ¥{total_amount:,.2f}  |  已付: ¥{total_paid:,.2f}"
        )
        bf_summary = QTextBlockFormat()
        bf_summary.setAlignment(Qt.AlignmentFlag.AlignLeft)
        bf_summary.setTopMargin(6)
        # 表格居中:左缩进 = (页宽 - 表宽) / 2 ≈ 15pt(表格 95% + A4),
        # 让汇总和表格左边对齐,不会被裁切到右边界外。
        bf_summary.setLeftMargin(15)
        bf_summary.setRightMargin(15)
        cf_summary = QTextCharFormat()
        cf_summary.setFont(QFont("Microsoft YaHei", 4, QFont.Weight.Bold))
        cursor.insertBlock(bf_summary)
        cursor.insertText(summary, cf_summary)

        # ⑤ 渲染:painter.setWindow 关键,否则内容画成 1/16.67 大小
        painter = QPainter()
        if not painter.begin(printer):
            return
        try:
            painter.setWindow(0, 0, int(page_w), int(page_h))
            doc.drawContents(painter)
        finally:
            painter.end()

    def _insert_report_table(self, cursor, rows):
        """用 QTextTable 插入报表数据表:水平居中、列宽比例合理、单元格边框稳。

        为什么不走 HTML:QTextDocument 的 HTML 解析器对 class border 支持差,
        即使内联 style 也偶发不画边框;QTextTable 原生 API 边框 100% 稳定。

        居中坑:width=100% 时 setAlignment(AlignHCenter) 没有可分配空间,
        表格看着"靠左"。这里把 width 设为 92% 留 8% 给居中分配。
        """
        from PyQt6.QtGui import (
            QTextTableFormat, QTextTableCellFormat, QTextLength,
            QTextFrameFormat, QBrush, QColor,
        )

        headers = ["产品", "型号", "数量", "单价", "金额", "客户姓名", "电话", "付款", "已付"]
        # 列宽比例(%,总和 100)— 按典型内容长度分配:
        # 产品名最长(地址/全称),给 22%;型号 8%;数字列各 5-10%;付款/已付较长
        col_widths = [22, 8, 5, 9, 10, 10, 10, 12, 14]
        n_cols = len(headers)
        n_rows = 1 + len(rows)
        border_brush = QBrush(QColor("black"))

        # 表格级格式:95% 宽度给居中留 5% 空间
        tf = QTextTableFormat()
        tf.setBorder(1.2)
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

        def write_cell(cell, text, *, bold=False, bg=None, border_w=0.6, pad=2, font_pt=5):
            """设 cell 边框/背景/字体/对齐,稳定可靠。

            字号策略:表头 5pt 加粗,数据 4pt(打印紧凑报表专用)。
            防行高被撑开:小 padding + 小字号 + 字段截断(在调用处 _trunc)。
            注:PyQt6 QTextCharFormat 没有 setTextOption(NoWrap),
            截断已保证内容不超长,无需再加 wrap 控制。
            """
            tcf = QTextTableCellFormat()
            if bg:
                tcf.setBackground(QColor(bg))
            tcf.setBorder(border_w)
            tcf.setBorderBrush(border_brush)
            tcf.setBorderStyle(QTextFrameFormat.BorderStyle.BorderStyle_Solid)
            tcf.setPadding(pad)
            cell.setFormat(tcf)
            cc = cell.firstCursorPosition()
            cf = QTextCharFormat()
            if bold:
                cf.setFontWeight(700)
            cf.setFont(QFont("Microsoft YaHei", font_pt))
            cc.insertText(str(text), cf)
            # block 居中
            cc2 = cell.firstCursorPosition()
            bf = QTextBlockFormat()
            bf.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            cc2.setBlockFormat(bf)

        # 表头:灰底加粗,5pt
        for c, h in enumerate(headers):
            write_cell(table.cellAt(0, c), h, bold=True, bg="#e5e7eb", font_pt=5)

        # 数据行:6pt 微软雅黑。不截断 — 让列宽自适应内容,
        # 长产品名/地址会自动换行(整张表的行高按内容自适应,符合用户要求"不要省略号")
        for r_idx, r in enumerate(rows, 1):
            amount = r["quantity"] * r["price"]
            paid = r.get("paid_amount") or 0
            typ_text = "销货" if r["type"] == "sell" else "进货"
            values = [
                r["product_name"] or "",                            # 产品(完整)
                r.get("product_model") or "—",                     # 型号(完整)
                str(r["quantity"]),
                f"{r['price']:,.2f}",
                f"{amount:,.2f}",
                r.get("customer_name") or "—",                      # 客户姓名(完整)
                r.get("customer_phone") or "—",                     # 电话(完整)
                f"{typ_text}·{r.get('payment_status') or '—'}",     # 付款(完整)
                f"{paid:,.2f}",
            ]
            for c, v in enumerate(values):
                write_cell(table.cellAt(r_idx, c), v, font_pt=6)

    def _do_export_excel(self):
        tbl = self.tabs.currentWidget()
        rows = self._get_checked_rows(tbl)
        if not rows:
            return
        path, _ = QFileDialog.getSaveFileName(self, "导出Excel", f"销货记录_{datetime.now().strftime('%Y%m%d%H%M%S')}.xlsx", "Excel Files (*.xlsx)")
        if not path:
            return
        try:
            from openpyxl import Workbook
            wb = Workbook()
            ws = wb.active
            ws.title = "销货记录"
            ws.append(["ID", "产品", "型号", "数量", "单价", "金额", "客户姓名", "住址", "电话", "付款情况", "付款金额"])
            for r in rows:
                ws.append([
                    r["id"], r["product_name"], r.get("product_model", ""),
                    r["quantity"], r["price"], r["quantity"] * r["price"],
                    r.get("customer_name", ""), r.get("customer_address", ""),
                    r.get("customer_phone", ""), r.get("payment_status", ""),
                    r.get("paid_amount") or 0
                ])
            wb.save(path)
            QMessageBox.information(self, "完成", f"已导出 {len(rows)} 条记录到:\n{path}")
        except Exception as e:
            QMessageBox.warning(self, "导出失败", str(e))

    def _get_checked_rows(self, tbl):
        rows = []
        for r in range(tbl.rowCount()):
            w = tbl.cellWidget(r, 0)
            if w:
                for child in w.findChildren(QCheckBox):
                    if child.checkState() == Qt.CheckState.Checked:
                        rows.append(tbl.item(r, 1).text())  # use ID to find record
                        break
        # convert IDs to record dicts
        from models.database import get_transactions
        all_rows = get_transactions(pid=self.product["id"])
        checked_ids = set(int(tbl.item(r, 1).text()) for r in range(tbl.rowCount())
                         if tbl.cellWidget(r, 0) and
                         any(cb.checkState() == Qt.CheckState.Checked
                             for cb in tbl.cellWidget(r, 0).findChildren(QCheckBox)))
        return [row for row in all_rows if row["id"] in checked_ids]

    def _update_print_export_buttons(self):
        tbl = self.tabs.currentWidget()
        checked = 0
        for r in range(tbl.rowCount()):
            w = tbl.cellWidget(r, 0)
            if w:
                for cb in w.findChildren(QCheckBox):
                    if cb.checkState() == Qt.CheckState.Checked:
                        checked += 1
                    break
        self.print_btn.setEnabled(checked)
        self.export_btn.setEnabled(checked)
        self.print_btn.setText(f"打印({checked})")
        self.export_btn.setText(f"导出Excel({checked})")

    def load_records(self):
        from models.database import get_transactions
        type_map = {"全部": None, "进货": "buy", "销货": "sell"}
        typ = type_map[self.type_combo.currentText()]
        # 日期范围(包含结束日全天 → date_to 拼 23:59:59,
        # 否则 SQLite 字符串比较会少最后一天)
        date_from = self.date_from.date_str()
        date_to = self.date_to.date_str() + " 23:59:59"

        records = get_transactions(
            pid=self.product["id"],
            typ=typ,
            date_from=date_from,
            date_to=date_to,
            product_name=self.f_product_name.text().strip() or None,
            product_model=self.f_model.text().strip() or None,
            customer_name=self.f_customer.text().strip() or None,
            customer_address=self.f_address.text().strip() or None,
            customer_phone=self.f_phone.text().strip() or None,
            payment_status=self.f_payment.currentText() if self.f_payment.currentText() != "全部" else None,
        )

        # 缓存 buy/sell 全量(分页用),渲染当前页
        self.records_buy = [r for r in records if r["type"] == "buy"]
        self.records_sell = [r for r in records if r["type"] == "sell"]
        self.current_page = 0
        self._render_current_page()

        total_in = sum(r["quantity"] * r["price"] for r in self.records_buy)
        total_out = sum(r["quantity"] * r["price"] for r in self.records_sell)
        self.summary_label.setText(
            f"进货: {len(self.records_buy)} 条 / ¥{total_in:.2f}  |  "
            f"销货: {len(self.records_sell)} 条 / ¥{total_out:.2f}  |  "
            f"利润: ¥{total_out - total_in:.2f}"
        )

    def _reset_filter(self):
        """重置所有筛选条件(日期/类型/产品/客户/住址/电话/付款),重查全表。"""
        self.type_combo.setCurrentIndex(0)
        self.f_product_name.clear()
        self.f_model.clear()
        self.f_customer.clear()
        self.f_address.clear()
        self.f_phone.clear()
        self.f_payment.setCurrentIndex(0)
        self.date_from.setDate(QDate.currentDate().addYears(-1))
        self.date_to.setDate(QDate.currentDate())
        self.load_records()

    def _open_global_query(self):
        """打开全局操作记录查询窗口(不限定商品)。"""
        dlg = TransactionQueryWindow(self)
        dlg.exec()

    # ── 分页 ─────────────────────────────────────
    def _current_records(self):
        """返回当前 tab 对应的全量记录(切 tab 不重新查 DB)。"""
        if self.tabs.currentIndex() == 0:
            return self.records_sell
        return self.records_buy

    def _render_current_page(self):
        """取当前 tab 当前页的数据,填表 + 更新分页 UI。"""
        all_recs = self._current_records()
        total = len(all_recs)
        pages = max(1, (total + self.per_page - 1) // self.per_page) if total else 1
        # 越界保护(过滤/分页变化后)
        if self.current_page >= pages:
            self.current_page = pages - 1
        if self.current_page < 0:
            self.current_page = 0
        start = self.current_page * self.per_page
        page = all_recs[start:start + self.per_page]
        tbl = self.tabs.currentWidget()
        self._fill_table(tbl, page)
        self.page_label.setText(f"第 {self.current_page + 1}/{pages} 页")
        self.prev_btn.setEnabled(self.current_page > 0)
        self.next_btn.setEnabled(self.current_page < pages - 1)
        # 不在这里调 _update_print_export_buttons,_fill_table 末尾会调

    def _prev_page(self):
        if self.current_page > 0:
            self.current_page -= 1
            self._render_current_page()

    def _next_page(self):
        all_recs = self._current_records()
        pages = max(1, (len(all_recs) + self.per_page - 1) // self.per_page) if all_recs else 1
        if self.current_page < pages - 1:
            self.current_page += 1
            self._render_current_page()

    def _on_page_size_changed(self, text):
        try:
            self.per_page = int(text)
        except (ValueError, TypeError):
            return
        self.current_page = 0
        self._render_current_page()

    def _delete_record(self, record):
        """删除一笔流水,同步回退库存(进货减库存,销货加库存并减已卖)。
        数据库层用 with conn 事务保证原子性。
        """
        amount = record["quantity"] * record["price"]
        typ_text = "销货" if record["type"] == "sell" else "进货"
        reply = QMessageBox.question(
            self, "确认删除",
            f"确定删除这笔「{record['product_name']}」{typ_text}记录吗?\n"
            f"数量: {record['quantity']}  金额: ¥{amount:.2f}\n"
            f"此操作会同步回退库存,且不可恢复。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            from models.database import delete_transaction
            delete_transaction(record["id"])
        except Exception as e:
            QMessageBox.critical(self, "删除失败", str(e))
            return
        QMessageBox.information(self, "完成", "记录已删除,库存已回退")
        # 重新查 → 切回正确页 → 刷新
        self.load_records()

    def _edit_record(self, record):
        dlg = QDialog(self)
        dlg.setWindowTitle("修改记录")
        dlg.setFixedSize(400, 380)
        dlg.setModal(True)
        layout = QVBoxLayout()
        layout.setSpacing(10)

        g = QGridLayout()
        g.setHorizontalSpacing(10)
        g.setVerticalSpacing(8)

        cname = self._row_dlg(g, "客户姓名:", 0, QLineEdit(record.get("customer_name") or ""))
        caddr = self._row_dlg(g, "客户住址:", 1, QLineEdit(record.get("customer_address") or ""))
        cphone = self._row_dlg(g, "客户电话:", 2, QLineEdit(record.get("customer_phone") or ""))

        lbl_pay = QLabel("付款情况:")
        lbl_pay.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lbl_pay.setFixedWidth(80)
        pay_combo = QComboBox()
        pay_combo.addItems(["付全款", "未付款", "部分付款"])
        if record.get("payment_status"):
            pay_combo.setCurrentText(record["payment_status"])
        g.addWidget(lbl_pay, 3, 0)
        g.addWidget(pay_combo, 3, 1)

        lbl_paid = QLabel("付款金额:")
        lbl_paid.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lbl_paid.setFixedWidth(80)
        paid_spin = QDoubleSpinBox()
        paid_spin.setRange(0, 99999999)
        paid_spin.setDecimals(2)
        paid_spin.setButtonSymbols(QDoubleSpinBox.ButtonSymbols.NoButtons)
        paid_spin.setValue(record.get("paid_amount") or 0)
        g.addWidget(lbl_paid, 4, 0)
        g.addWidget(paid_spin, 4, 1)

        qty_lbl = self._row_dlg(g, "数量:", 5,
            QSpinBox() if record["type"] == "buy"
            else QSpinBox())
        qty_lbl.setRange(1, 999999)
        qty_lbl.setValue(record["quantity"])
        qty_lbl.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)

        # 付款方式改变时,自动同步付款金额(总额 = 当前数量 × 单价)
        unit_price = record.get("price") or 0
        def _on_pay_changed(text):
            if text == "付全款":
                paid_spin.setValue(qty_lbl.value() * unit_price)
            elif text == "未付款":
                paid_spin.setValue(0)
            # 部分付款:保留用户已输入的值,不强制改动
        pay_combo.currentTextChanged.connect(_on_pay_changed)

        layout.addLayout(g)
        layout.addStretch()

        btns = QHBoxLayout()
        btns.addStretch()
        save_btn = QPushButton("保存")
        save_btn.setFixedSize(80, 34)
        save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        save_btn.clicked.connect(lambda: self._save_record(
            dlg, record, cname.text().strip(), caddr.text().strip(),
            cphone.text().strip(), pay_combo.currentText(),
            paid_spin.value(), qty_lbl.value()
        ))
        primary_button(save_btn)
        cancel_btn = QPushButton("取消")
        cancel_btn.setFixedSize(80, 34)
        cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel_btn.clicked.connect(dlg.reject)
        btns.addWidget(save_btn)
        btns.addWidget(cancel_btn)
        layout.addLayout(btns)

        dlg.setLayout(layout)
        dlg.exec()

    def _row_dlg(self, grid, label, row, widget):
        lbl = QLabel(label)
        lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lbl.setFixedWidth(80)
        grid.addWidget(lbl, row, 0)
        grid.addWidget(widget, row, 1)
        return widget

    def _save_record(self, dlg, record, cname, caddr, cphone, payment, paid_amt, new_qty):
        from models.database import get_connection
        conn = get_connection()
        conn.execute("""
            UPDATE transactions SET
                customer_name=?, customer_address=?, customer_phone=?,
                payment_status=?, paid_amount=?, quantity=?
            WHERE id=?
        """, (cname, caddr, cphone, payment, paid_amt, new_qty, record["id"]))
        # 同步库存
        diff = new_qty - record["quantity"]
        if diff != 0:
            if record["type"] == "buy":
                conn.execute("UPDATE products SET stock=stock+? WHERE id=?", (diff, record["product_id"]))
            else:
                conn.execute("UPDATE products SET stock=stock-?, sold=sold+? WHERE id=?",
                            (diff, diff, record["product_id"]))
        conn.commit()
        conn.close()
        dlg.accept()
        self.load_records()
        QMessageBox.information(self, "完成", "记录已修改")

    def _fill_table(self, tbl, rows):
        tbl.setRowCount(len(rows))
        for i, r in enumerate(rows):
            # 复选框
            cb = QCheckBox()
            cb.setCheckState(Qt.CheckState.Unchecked)
            cb.stateChanged.connect(self._update_print_export_buttons)
            w = QWidget()
            l = QHBoxLayout(w)
            l.addWidget(cb, alignment=Qt.AlignmentFlag.AlignCenter)
            l.setContentsMargins(0,0,0,0)
            tbl.setCellWidget(i, 0, w)

            tbl.setItem(i, 1, QTableWidgetItem(str(r["id"])))
            tbl.setItem(i, 2, QTableWidgetItem(r["product_name"]))
            tbl.setItem(i, 3, QTableWidgetItem(r.get("product_model") or "—"))
            tbl.setItem(i, 4, QTableWidgetItem(str(r["quantity"])))
            tbl.setItem(i, 5, QTableWidgetItem(f"¥{r['price']:.2f}"))
            tbl.setItem(i, 6, QTableWidgetItem(f"¥{r['quantity'] * r['price']:.2f}"))
            # 客户姓名/住址/电话:内容被列宽省略时,鼠标悬停看完整内容
            cust_name = r.get("customer_name") or "—"
            cust_addr = r.get("customer_address") or "—"
            cust_phone = r.get("customer_phone") or "—"
            self._set_cell(tbl, i, 7, cust_name, tooltip=cust_name)
            self._set_cell(tbl, i, 8, cust_addr, tooltip=cust_addr)
            self._set_cell(tbl, i, 9, cust_phone, tooltip=cust_phone)
            tbl.setItem(i, 10, QTableWidgetItem(r.get("payment_status") or "—"))
            paid = r.get("paid_amount")
            tbl.setItem(i, 11, QTableWidgetItem(f"¥{paid:.2f}" if paid else "—"))

            # 操作列(仅管理员):修改 + 删除
            if self.is_admin:
                op_w = QWidget()
                # 覆盖全局 QSS padding,并用小字号:让 38px 宽按钮也能装下"修改/删除"两字不裁剪
                op_w.setStyleSheet(
                    "QPushButton { padding: 1px 3px; font-size: 12px; }"
                    "QPushButton:hover { padding: 1px 3px; font-size: 12px; }"
                    "QPushButton:pressed { padding: 1px 3px; font-size: 12px; }"
                )
                op_layout = QHBoxLayout(op_w)
                op_layout.setContentsMargins(1, 1, 1, 1)
                op_layout.setSpacing(2)

                edit_btn = QPushButton("修改")
                edit_btn.setFixedSize(38, 22)
                edit_btn.setCursor(Qt.CursorShape.PointingHandCursor)
                edit_btn.clicked.connect(lambda _, rec=r: self._edit_record(rec))
                op_layout.addWidget(edit_btn)

                del_btn = QPushButton("删除")
                del_btn.setFixedSize(38, 22)
                del_btn.setCursor(Qt.CursorShape.PointingHandCursor)
                del_btn.setStyleSheet(
                    "QPushButton { color: #dc2626; font-size: 12px; }"
                    "QPushButton:hover { border-color: #dc2626; color: #dc2626; font-size: 12px; }"
                )
                del_btn.clicked.connect(lambda _, rec=r: self._delete_record(rec))
                op_layout.addWidget(del_btn)
                tbl.setCellWidget(i, 12, op_w)
        self._update_print_export_buttons()

    def _set_cell(self, tbl, row, col, text, tooltip=None):
        """统一的 cell 设置:居中 + 可选 tooltip(供长字段悬停看完整内容)。"""
        item = QTableWidgetItem(text)
        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        if tooltip and tooltip != "—":
            item.setToolTip(tooltip)
        tbl.setItem(row, col, item)
        return item