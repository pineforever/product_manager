# -*- coding: utf-8 -*-
# SellMultipleDialog - merged single/batch sell + buy in one dialog
# Keeps sale_no, payment_status, print from original TransDialog

from datetime import datetime


class SellMultipleDialog(QDialog):
    def __init__(self, products, is_admin, current_user, trans_type="sell"):
        super().__init__()
        self.products = products          # list (batch) or dict (single)
        self.is_admin = is_admin
        self.current_user = current_user
        self.trans_type = trans_type
        self.is_single = isinstance(products, dict)
        self.selected = []
        self.init_ui()

    def init_ui(self):
        title = "进货" if self.trans_type == "buy" else "销货"
        self.setWindowTitle(title)
        self.setFixedSize(600, self.is_single and 480 or 560)
        self.setModal(True)

        layout = QVBoxLayout()
        layout.setSpacing(10)

        if self.is_single:
            # ---------- Single product mode ----------
            p = self.products
            info = QLabel(f"商品: {p['name']}  型号: {p.get('model','—')}  库存: {p['stock']}  单价: ¥{p['price']:.2f}")
            info.setStyleSheet("color:#34495e; font-size:13px; padding:4px; background:#ecf0f1;")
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
            self.total_lbl.setStyleSheet("font-size:14px; font-weight:bold; color:#e74c3c;")
            layout.addWidget(self.total_lbl)
        else:
            # ---------- Batch mode ----------
            summary_txt = f"已选 {len(self.products)} 种商品"
            layout.addWidget(QLabel(summary_txt))

            self.table = QTableWidget()
            self.table.setColumnCount(5)
            self.table.setHorizontalHeaderLabels(["商品名称", "型号", "单价", "库存", "销售数量"])
            self.table.setColumnWidth(0, 180)
            self.table.setColumnWidth(1, 100)
            self.table.setColumnWidth(2, 70)
            self.table.setColumnWidth(3, 50)
            self.table.setColumnWidth(4, 80)
            self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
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
                self.table.setCellWidget(i, 4, spin)
            layout.addWidget(self.table)

            self.summary = QLabel("已选 0 种，总数量 0，总金额 ¥0.00")
            self.summary.setStyleSheet("font-size:13px; font-weight:bold; padding:4px;")
            layout.addWidget(self.summary)

            for i in range(len(self.products)):
                spin = self.table.cellWidget(i, 4)
                if spin:
                    spin.valueChanged.connect(self._update_summary)

        # ---------- Payment / Sale No (sell only) ----------
        if self.trans_type == "sell":
            self.sale_no = f"ST{datetime.now().strftime('%Y%m%d%H%M%S')}"
            pg = QGridLayout()
            pg.setHorizontalSpacing(8)
            pg.addWidget(QLabel("销售编号:"), 0, 0)
            self.sale_no_val = QLabel(self.sale_no)
            self.sale_no_val.setStyleSheet("color:#2980b9; font-weight:bold; font-size:13px;")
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

        # ---------- Buttons ----------
        btns = QHBoxLayout()
        btns.addStretch()
        ok_btn = QPushButton("确定")
        ok_btn.setFixedSize(80, 34)
        ok_btn.clicked.connect(self._on_ok)
        cancel_btn = QPushButton("取消")
        cancel_btn.setFixedSize(80, 34)
        cancel_btn.clicked.connect(self.reject)
        btns.addWidget(ok_btn)
        btns.addWidget(cancel_btn)
        layout.addLayout(btns)

        self.setLayout(layout)
        self._update_summary()

    def _update_summary(self):
        if self.is_single:
            qty = self.qty_spin.value()
            price = self.price_spin.value()
            total = qty * price
            self.total_lbl.setText(f"总金额: ¥{total:,.2f}")
        else:
            total_qty = 0
            total_amount = 0.0
            for i, p in enumerate(self.products):
                spin = self.table.cellWidget(i, 4)
                if spin:
                    qty = spin.value()
                    if qty > 0:
                        total_qty += qty
                        total_amount += qty * p["price"]
            count = sum(
                1 for i in range(self.table.rowCount())
                if self.table.cellWidget(i, 4) and self.table.cellWidget(i, 4).value() > 0
            )
            self.summary.setText(f"已选 {count} 种，总数量 {total_qty}，总金额 ¥{total_amount:,.2f}")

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
            self.selected = []
            for i, p in enumerate(self.products):
                spin = self.table.cellWidget(i, 4)
                qty = spin.value() if spin else 0
                if qty > 0:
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
            return {
                "name": self.cname_input.text().strip(),
                "phone": self.cphone_input.text().strip(),
                "address": self.caddr_input.text().strip(),
                "payment_status": self.pay_combo.currentText(),
                "paid_amount": self.paid_spin.value(),
                "sale_no": self.sale_no,
            }
        else:
            return {
                "supplier": self.supplier_input.text().strip(),
                "phone": self.supplier_phone_input.text().strip(),
            }

    # ----- Print -----
    def _print_lines(self, printer, rows, footer_text=""):
        painter = QPainter()
        if not painter.begin(printer):
            return
        try:
            page_rect = printer.pageRect(QPrinter.Unit.Point)
            dpi = printer.resolution()
            pt_to_px = dpi / 72.0
            left = 36.0
            line_h = 28.0
            y = 36.0

            font = QFont("Microsoft YaHei", 9)
            painter.setFont(font)
            fm = painter.fontMetrics()

            for kind, data in rows:
                if kind == "sep":
                    painter.drawLine(int(left), int(y + fm.ascent() / 2), int(page_rect.width() - left), int(y + fm.ascent() / 2))
                    y += line_h
                elif kind == "title":
                    font_t = QFont("Microsoft YaHei", 16, QFont.Weight.Bold)
                    painter.setFont(font_t)
                    fw = fm.width(data)
                    painter.drawText(int((page_rect.width() - fw) / 2.0), int(y + fm.ascent()), data)
                    y += line_h * 1.5
                    painter.setFont(font)
                elif kind == "field2":
                    # data = (lbl1, val1, lbl2, val2, lbl3, val3)
                    x = left
                    cols = (data[i] for i in range(0, 6, 2))
                    vals = (str(data[i]) for i in range(1, 6, 2))
                    for lbl, val in zip(cols, vals):
                        painter.drawText(int(x), int(y + fm.ascent()), lbl + ": " + val)
                        x += 170.0
                    y += line_h
                elif kind == "row":
                    x = left
                    for txt in data:
                        painter.drawText(int(x), int(y + fm.ascent()), str(txt))
                        x += 100.0
                    y += line_h
                elif kind == "total_row":
                    font_b = QFont("Microsoft YaHei", 10, QFont.Weight.Bold)
                    painter.setFont(font_b)
                    x = left
                    for i, txt in enumerate(data):
                        col_w = 100.0 if i % 2 == 0 else 80.0
                        painter.drawText(int(x), int(y + fm.ascent()), str(txt))
                        x += col_w
                    y += line_h
                    painter.setFont(font)
            if footer_text:
                y = page_rect.height() - 36.0
                painter.drawText(int(left), int(y + fm.ascent()), footer_text)
            painter.end()
        except Exception as e:
            painter.end()
            raise RuntimeError(f"打印出错: {e}")

    def _build_print_lines(self, items, customer, now_str):
        # items = list of {"product", "quantity", "price"}
        total = sum(item["quantity"] * item["product"]["price"] for item in items)
        rows = [
            ("title", "【商品销货单】"),
            ("sep", None),
            ("field2", ("客户", customer.get("name", "—"), "销售编号", customer.get("sale_no", "—"), "电话", customer.get("phone", "—"))),
            ("field2", ("地址", customer.get("address", "—"), "日期时间", now_str, "摘要", "")),
        ]
        pay_status = customer.get("payment_status", "付全款")
        if pay_status == "部分付款":
            paid = customer.get("paid_amount", 0)
            rows.append(("field2", (
                "付款情况", pay_status,
                "实付金额", f"¥{paid:.2f}",
                "未付金额", f"¥{total - paid:.2f}"
            )))
        else:
            rows.append(("field2", (
                "付款情况", pay_status,
                "合计", f"¥{total:.2f}",
                "", ""
            )))
        rows += [
            ("sep", None),
            ("total_row", ("商品名称", "型号", "数量", "单价", "金额", "")),
            ("sep", None),
        ]
        for item in items:
            p = item["product"]
            unit_price = p["price"]
            amount = item["quantity"] * unit_price
            rows.append(("row", (p["name"], p.get("model", "—")[:12], item["quantity"], f"¥{unit_price:.2f}", f"¥{amount:.2f}", "")))
        rows.append(("sep", None))
        rows.append(("total_row", ("", "", "", "合计", f"¥{total:.2f}", "")))
        return rows

    def do_print(self, items, customer):
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        dlg = QPrintDialog(printer)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                self._print_lines(printer, self._build_print_lines(items, customer, now_str))
            except Exception as e:
                QMessageBox.warning(self, "打印失败", f"打印时出错:\n{e}")
            else:
                QMessageBox.information(self, "完成", "销货已完成！")
        else:
            QMessageBox.information(self, "完成", "销货已保存（打印已取消）。")
        self.accept()