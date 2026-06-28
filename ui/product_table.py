import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QTableWidget, QTableWidgetItem, QHeaderView, QPushButton, QLabel, QMessageBox, QDialog, QToolTip,
    QLineEdit, QComboBox
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QGuiApplication, QPixmap, QPainter, QFont, QColor, QCursor
from PyQt6.QtPrintSupport import QPrinter, QPrintDialog, QPrintPreviewDialog
from PyQt6.QtCore import pyqtSlot

from ui.dialogs import ProductDialog, TransDialog, RecordDialog, SellMultipleDialog
from ui.style import primary_button
from ui.categories import CATEGORIES
from models.database import get_products_by_category, get_all_products, delete_product, record_transaction


class ProductTable(QWidget):
    def __init__(self, category, is_admin, current_user):
        super().__init__()
        self.category = category
        self.is_admin = is_admin
        self.current_user = current_user
        # 分页状态
        self.current_page = 0
        self.per_page = 20
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(14, 14, 14, 10)
        layout.setSpacing(10)

        # 工具栏
        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)
        self.add_btn = QPushButton("+ 新增商品")
        self.add_btn.setFixedHeight(34)
        self.add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_btn.clicked.connect(self.add_product)
        primary_button(self.add_btn)
        toolbar.addWidget(self.add_btn)
        # 模糊搜索:按名称/型号/备注 匹配(大小写不敏感)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 搜索: 名称 / 型号 / 备注")
        self.search_input.setFixedHeight(34)
        self.search_input.setFixedWidth(260)
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self._on_search_changed)
        toolbar.addWidget(self.search_input)
        toolbar.addStretch()
        self.total_label = QLabel()
        self.total_label.setStyleSheet("color: #6b7280; font-size: 12px;")
        toolbar.addWidget(self.total_label)
        refresh_btn = QPushButton("刷新")
        refresh_btn.setFixedHeight(34)
        refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        refresh_btn.clicked.connect(self.load_data)
        toolbar.addWidget(refresh_btn)
        if self.is_admin:
            sell_multi_btn = QPushButton("批量销货")
            sell_multi_btn.setFixedHeight(34)
            sell_multi_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            sell_multi_btn.setStyleSheet(
                "QPushButton { color: #1e40af; border: 1px solid #1e40af; font-weight: 600; }"
                "QPushButton:hover { background: #eff6ff; }"
            )
            sell_multi_btn.clicked.connect(self.sell_multiple)
            toolbar.addWidget(sell_multi_btn)
        layout.addLayout(toolbar)

        # 表格
        # 列: ID/名称/型号/库存/已卖出/单价/进价(管理员)/备注/所在位置(管理员)/供货商(管理员)/供货商电话(管理员)/图片/操作
        self.table = QTableWidget()
        self._setup_columns()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(44)
        layout.addWidget(self.table)

        # ── 分页底栏 ──
        bottom_bar = QHBoxLayout()
        bottom_bar.setSpacing(8)
        bottom_bar.addStretch()

        bottom_bar.addWidget(QLabel("每页"))
        self.page_size_combo = QComboBox()
        self.page_size_combo.addItems(["20", "50", "100"])
        self.page_size_combo.setCurrentText(str(self.per_page))
        self.page_size_combo.setFixedWidth(70)
        self.page_size_combo.currentIndexChanged.connect(self._on_page_size_changed)
        bottom_bar.addWidget(self.page_size_combo)
        bottom_bar.addWidget(QLabel("条"))

        bottom_bar.addSpacing(8)
        self.prev_btn = QPushButton("上一页")
        self.prev_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.prev_btn.clicked.connect(self._prev_page)
        bottom_bar.addWidget(self.prev_btn)
        self.page_label = QLabel("第 1/1 页")
        self.page_label.setStyleSheet("padding: 0 8px; color: #6b7280;")
        bottom_bar.addWidget(self.page_label)
        self.next_btn = QPushButton("下一页")
        self.next_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.next_btn.clicked.connect(self._next_page)
        bottom_bar.addWidget(self.next_btn)

        layout.addLayout(bottom_bar)

        self.setLayout(layout)
        self.load_data()

    def _setup_columns(self):
        if self.is_admin:
            headers = ["ID","名称","型号","库存","已卖出","单价","备注","详情","图片","操作"]
            self.table.setColumnCount(10)
        else:
            headers = ["ID","名称","型号","库存","已卖出","单价","备注","图片","操作"]
            self.table.setColumnCount(9)
        self.table.setHorizontalHeaderLabels(headers)

        # 固定列宽
        self.table.setColumnWidth(0, 45)   # ID
        self.table.setColumnWidth(1, 120)  # 名称(给个最小宽度,防止被挤掉)
        self.table.setColumnWidth(2, 70)   # 型号
        self.table.setColumnWidth(3, 55)   # 库存
        self.table.setColumnWidth(4, 55)   # 已卖出
        self.table.setColumnWidth(5, 70)   # 单价

        if self.is_admin:
            self.table.setColumnWidth(6, 120)  # 备注
            self.table.setColumnWidth(7, 250)  # 详情（分行展示 进价/供货商/电话）
            self.table.setColumnWidth(8, 60)   # 图片
            self.table.setColumnWidth(9, 280) # 操作(5按钮 48×5 + 间距 3×4 = 252,留 28px 居中)
        else:
            self.table.setColumnWidth(6, 160)  # 备注
            self.table.setColumnWidth(7, 60)   # 图片
            self.table.setColumnWidth(8, 180)  # 操作(3按钮 48×3 + 间距 3×2 = 150,留 30px 居中)
        self.table.horizontalHeader().setStretchLastSection(False)

    def load_data(self):
        # 取全量商品,过滤(分类 + 关键字)在 _filter_products 里做。
        # 这样搜索框可以跨分类搜;无关键字时按当前 Tab 分类过滤。
        self._all_products = get_all_products()
        self.current_page = 0
        self._render_table()

    def _on_search_changed(self, text):
        # 搜索框变化时按当前关键字重新渲染,不清空 _all_products
        # 搜索结果变了,回到第一页
        self.current_page = 0
        self._render_table()

    def _filter_products(self):
        """过滤逻辑:
        - 无关键字:只显示当前 Tab 分类(self.category)
        - 有关键字:跨分类搜(全库匹配名称/型号/备注)
        """
        kw = self.search_input.text().strip().lower() if hasattr(self, "search_input") else ""
        result = []
        for p in self._all_products:
            # 无关键字时按当前分类过滤;有关键字时跨分类搜
            if not kw and p.get("category") != self.category:
                continue
            if kw:
                haystacks = (
                    (p.get("name") or "").lower(),
                    (p.get("model") or "").lower(),
                    (p.get("remark") or "").lower(),
                )
                if not any(kw in h for h in haystacks):
                    continue
            result.append(p)
        return result

    def _render_table(self):
        products = self._filter_products()
        total = len(products)
        pages = self._total_pages()

        # 安全截断:若 current_page 越界(过滤/切换每页条数后可能发生),回退到末页
        if pages > 0 and self.current_page >= pages:
            self.current_page = pages - 1
        if self.current_page < 0:
            self.current_page = 0

        # 取当前页切片
        start = self.current_page * self.per_page
        end = start + self.per_page
        page_data = products[start:end]

        self.table.setRowCount(len(page_data))

        total_stock = sum(p["stock"] for p in self._all_products)
        total_sold = sum(p["sold"] for p in self._all_products)
        if products is self._all_products or len(products) == len(self._all_products):
            self.total_label.setText(f"共 {len(self._all_products)} 款  |  库存: {total_stock}  |  已销: {total_sold}")
        else:
            self.total_label.setText(
                f"匹配 {len(products)} / {len(self._all_products)} 款  |  "
                f"库存(全部): {total_stock}  |  已销(全部): {total_sold}"
            )

        for i, p in enumerate(page_data):
            col = 0
            self.table.setItem(i, col, QTableWidgetItem(str(p["id"]))); col += 1
            self.table.setItem(i, col, QTableWidgetItem(p["name"])); col += 1
            self.table.setItem(i, col, QTableWidgetItem(p["model"] or "—")); col += 1
            self.table.setItem(i, col, QTableWidgetItem(str(p["stock"]))); col += 1
            self.table.setItem(i, col, QTableWidgetItem(str(p["sold"]))); col += 1
            self.table.setItem(i, col, QTableWidgetItem(f"¥{p['price']:.2f}")); col += 1

            if self.is_admin:
                # 备注（col 6）：点击显示完整文字
                remark_text = p["remark"] or ""
                display = remark_text if len(remark_text) <= 10 else remark_text[:10] + "…"
                remark_lbl = QLabel(display)
                remark_lbl.setStyleSheet("padding-left: 4px; font-size: 12px;")
                remark_lbl.setCursor(Qt.CursorShape.PointingHandCursor)
                remark_lbl.setProperty("_full", remark_text)
                remark_lbl.setProperty("_shown", False)
                remark_lbl.setToolTip(remark_text)
                remark_lbl.mousePressEvent = lambda e, lbl=remark_lbl: self._toggle_remark(lbl)
                self.table.setCellWidget(i, col, remark_lbl)
                col += 1
                # 详情格（col 7）：点击切换显示/隐藏进价、供货商、电话
                detail_label = QLabel("******")
                detail_label.setStyleSheet("color: #ea580c; font-weight: 600; font-size: 13px; padding-left: 4px;")
                detail_label.setCursor(Qt.CursorShape.PointingHandCursor)
                detail_label.setWordWrap(True)  # 过长自动换行兜底
                full_detail = f"进价: ¥{p['cost']:.2f}  供货商: {p.get('supplier') or '—'}  电话: {p.get('supplier_phone') or '—'}"
                # 展开后用三行展示，避免在一行内被截断
                display_detail = f"进价: ¥{p['cost']:.2f}\n供货商: {p.get('supplier') or '—'}\n电话: {p.get('supplier_phone') or '—'}"
                detail_label.setToolTip(display_detail)
                detail_label.setProperty("_secret", display_detail)
                # 记住原始行高 + 行号，cell widget 的 pos()/indexAt 不可靠，直接存行号
                # 用 44 一致(过滤后 i==0 不再是原表第 0 行,不能根据 i 推断原行高)
                detail_label.setProperty("_orig_h", 44)
                detail_label.setProperty("_row", i)
                detail_label.setProperty("_shown", False)
                detail_label.mousePressEvent = lambda e, lbl=detail_label: self._toggle_detail(lbl)
                self.table.setCellWidget(i, col, detail_label)
                col += 1
            else:
                self.table.setItem(i, col, QTableWidgetItem(p["remark"] or "")); col += 1

            # 图片列
            img_w = QWidget()
            img_layout = QHBoxLayout(img_w)
            img_layout.setContentsMargins(2, 2, 2, 2)
            img_layout.setSpacing(2)
            if p.get("image_path") and os.path.exists(p["image_path"]):
                btn = QPushButton("预览")
                btn.setFixedSize(52, 28)
                btn.setCursor(Qt.CursorShape.PointingHandCursor)
                btn.clicked.connect(lambda _, path=p["image_path"]: self._show_image(path))
                img_layout.addWidget(btn)
            else:
                lbl = QLabel("无")
                lbl.setStyleSheet("color: #bbb; font-size: 11px;")
                img_layout.addWidget(lbl)
            self.table.setCellWidget(i, col, img_w)
            col += 1

            self._add_buttons(i, p, col)

        self._update_page_buttons()

    def _total_pages(self):
        if self.per_page <= 0:
            return 0
        n = len(self._filter_products())
        return (n + self.per_page - 1) // self.per_page

    def _update_page_buttons(self):
        pages = self._total_pages()
        current = self.current_page + 1
        self.page_label.setText(f"第 {current}/{pages} 页")
        self.prev_btn.setEnabled(self.current_page > 0)
        self.next_btn.setEnabled(self.current_page < pages - 1)

    def _prev_page(self):
        if self.current_page > 0:
            self.current_page -= 1
            self._render_table()

    def _next_page(self):
        if self.current_page < self._total_pages() - 1:
            self.current_page += 1
            self._render_table()

    def _on_page_size_changed(self):
        try:
            self.per_page = int(self.page_size_combo.currentText())
        except (ValueError, AttributeError):
            return
        self.current_page = 0
        self._render_table()

    def _show_image(self, path):
        dlg = QDialog(self)
        dlg.setWindowTitle("图片预览")
        dlg.setModal(True)
        layout = QVBoxLayout()
        lbl = QLabel()
        pix = QPixmap(path)
        # 限制最大 600x500
        if pix.width() > 600 or pix.height() > 500:
            pix = pix.scaled(600, 500, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        lbl.setPixmap(pix)
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(lbl)
        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(dlg.accept)
        layout.addWidget(close_btn)
        dlg.setLayout(layout)
        dlg.exec()

    def _add_buttons(self, row, product, op_col):
        # 操作列按钮:居中(左右 stretch),按钮大小 48×26,列宽足够不被裁剪
        btn_w = QWidget()
        # 覆盖全局 QSS 的 QPushButton padding(全局 5px 14px),
        # 否则 48px 宽按钮的文字区只有 48-28=20px,装不下 2 个汉字(约 24px)→ 文字被裁切
        btn_w.setStyleSheet(
            "QPushButton { padding: 2px 4px; }"
            "QPushButton:hover { padding: 2px 4px; }"
            "QPushButton:pressed { padding: 2px 4px; }"
        )
        btn_layout = QHBoxLayout(btn_w)
        btn_layout.setContentsMargins(0, 0, 0, 0)
        btn_layout.setSpacing(3)
        btn_layout.addStretch()

        if self.is_admin:
            edit_btn = QPushButton("修改")
            edit_btn.setFixedSize(48, 26)
            edit_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            edit_btn.clicked.connect(lambda _, p=product: self.edit_product(p))
            btn_layout.addWidget(edit_btn)

            del_btn = QPushButton("删除")
            del_btn.setFixedSize(48, 26)
            del_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            del_btn.setStyleSheet("QPushButton { color: #dc2626; } QPushButton:hover { border-color: #dc2626; color: #dc2626; }")
            del_btn.clicked.connect(lambda _, p=product: self.delete_product(p))
            btn_layout.addWidget(del_btn)

        buy_btn = QPushButton("进货")
        buy_btn.setFixedSize(48, 26)
        buy_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        buy_btn.setStyleSheet("QPushButton { color: #16a34a; font-weight: 600; } QPushButton:hover { border-color: #16a34a; color: #16a34a; }")
        buy_btn.clicked.connect(lambda _, p=product: self.trans_product(p, "buy"))
        btn_layout.addWidget(buy_btn)

        sell_btn = QPushButton("销货")
        sell_btn.setFixedSize(48, 26)
        sell_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        sell_btn.setStyleSheet("QPushButton { color: #1e40af; font-weight: 600; } QPushButton:hover { border-color: #1e40af; color: #1e40af; }")
        sell_btn.clicked.connect(lambda _, p=product: self.trans_product(p, "sell"))
        btn_layout.addWidget(sell_btn)

        record_btn = QPushButton("记录")
        record_btn.setFixedSize(48, 26)
        record_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        record_btn.clicked.connect(lambda _, p=product: self.show_records(p))
        btn_layout.addWidget(record_btn)

        btn_layout.addStretch()
        self.table.setCellWidget(row, op_col, btn_w)

    def _toggle_detail(self, lbl):
        if lbl.property("_shown"):
            lbl.setText("******")
            lbl.setStyleSheet("color: #ea580c; font-weight: 600; font-size: 13px; padding-left: 4px;")
            lbl.setProperty("_shown", False)
            self._adjust_detail_row(lbl, expanded=False)
        else:
            lbl.setText(lbl.property("_secret"))
            lbl.setStyleSheet("color: #1e40af; font-weight: 600; font-size: 13px; padding-left: 4px;")
            lbl.setProperty("_shown", True)
            self._adjust_detail_row(lbl, expanded=True)

    def _adjust_detail_row(self, lbl, expanded):
        # 展开时把行高撑大以容纳 3 行文字，折叠时还原为原行高
        # 直接用 label 上存的行号，避免 cell widget 的 pos()/indexAt 失效
        row = lbl.property("_row")
        if row is None or row < 0:
            return
        if expanded:
            self.table.setRowHeight(row, 100)
        else:
            self.table.setRowHeight(row, lbl.property("_orig_h") or 44)

    def _toggle_remark(self, lbl):
        if lbl.property("_shown"):
            txt = lbl.property("_full") or ""
            lbl.setText(txt if len(txt) <= 10 else txt[:10] + "…")
            lbl.setProperty("_shown", False)
        else:
            lbl.setText(lbl.property("_full") or "")
            lbl.setProperty("_shown", True)

    def add_product(self):
        dlg = ProductDialog(is_admin=self.is_admin)
        if dlg.exec():
            from models.database import add_product
            data = dlg.get_data()
            add_product(self.category, data["name"], data["model"],
                       data["stock"], data["price"], data["cost"],
                       data["location"], data["supplier"], data["supplier_phone"],
                       data["image_path"], data["remark"])
            self.load_data()

    def edit_product(self, product):
        dlg = ProductDialog(product=product, is_admin=self.is_admin)
        if dlg.exec():
            from models.database import update_product
            data = dlg.get_data()
            update_product(product["id"], data["name"], data["model"],
                           data["stock"], product["sold"], data["price"],
                           data["cost"], data["location"], data["supplier"],
                           data["supplier_phone"], data["image_path"], data["remark"])
            self.load_data()

    def delete_product(self, product):
        reply = QMessageBox.question(self, "确认删除",
                                      f"确定删除「{product['name']}」吗？此操作不可恢复。",
                                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            delete_product(product["id"])
            self.load_data()

    def trans_product(self, product, trans_type):
        if trans_type == "sell" and product["stock"] <= 0:
            QMessageBox.information(self, "提示", "库存为0，无法销货")
            return
        dlg = SellMultipleDialog(self.is_admin, self.current_user, trans_type, product=product)
        if dlg.exec():
            selected = dlg.get_selected()
            customer = dlg.get_customer()
            # 先把所有交易写完,再统一打印一次。
            # 旧版把 do_print/return 放在循环内,导致多项时只处理首项就退出。
            try:
                for item in selected:
                    p = item["product"]
                    qty = item["quantity"]
                    price = item.get("price", p["price"])
                    if trans_type == "buy":
                        record_transaction(p["id"], p["name"], p.get("model", ""),
                                          trans_type, qty, price, self.current_user["username"],
                                          "", "", "", "", 0, "")
                    else:
                        record_transaction(p["id"], p["name"], p.get("model", ""),
                                          trans_type, qty, price, self.current_user["username"],
                                          customer["name"], customer["address"], customer["phone"],
                                          customer.get("payment_status", "付全款"),
                                          customer.get("paid_amount", 0),
                                          customer.get("sale_no", ""))
            except ValueError as e:
                QMessageBox.warning(self, "交易失败", str(e))
                self.load_data()
                return
            if trans_type == "sell" and selected:
                dlg.do_print(selected, customer)
            self.load_data()

    def show_records(self, product):
        dlg = RecordDialog(product=product, is_admin=self.is_admin)
        dlg.exec()
        self.load_data()

    def sell_multiple(self):
        # 把当前 Tab 的分类传给 SellMultipleDialog 作为默认分类,
        # 弹窗内部允许用户切换分类。
        dlg = SellMultipleDialog(self.is_admin, self.current_user, "sell",
                                  default_category=self.category)
        if dlg.exec():
            selected = dlg.get_selected()
            customer = dlg.get_customer()
            try:
                for item in selected:
                    p = item["product"]
                    record_transaction(p["id"], p["name"], p.get("model", ""),
                                       "sell", item["quantity"], p["price"],
                                       self.current_user["username"],
                                       customer["name"], customer["address"], customer["phone"],
                                       customer.get("payment_status", "付全款"),
                                       customer.get("paid_amount", 0),
                                       customer.get("sale_no", ""))
            except ValueError as e:
                QMessageBox.warning(self, "交易失败", str(e))
                self.load_data()
                return
            dlg.do_print(selected, customer)
            self.load_data()