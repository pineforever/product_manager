with open('ui/dialogs.py', 'r', encoding='utf-8') as f:
    content = f.read()

old = '''    def _on_accept(self):
        from models.database import record_transaction
        data = self.get_data()
        record_transaction(
            self.product["id"], self.product["name"], self.product.get("model", ""),
            self.trans_type, data["quantity"], data["price"],
            "admin",
            data.get("customer_name", ""), data.get("customer_address", ""),
            data.get("customer_phone", ""), data.get("payment_status", ""),
            data.get("paid_amount", 0), data.get("sale_no", "")
        )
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
                    QMessageBox.warning(self, "打印失败", f"打印时出错:\\n{e}\\n\\n{traceback.format_exc()}")
            else:
                QMessageBox.information(self, "完成", "销货已保存，打印已取消。")
        else:
            QMessageBox.information(self, "完成", "进货已保存！")
        self.accept()'''

new = '''    def _on_accept(self):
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
            QMessageBox.critical(self, "数据库错误", f"保存失败:\\n{e}\\n\\n{traceback.format_exc()}")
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
                    QMessageBox.warning(self, "打印失败", f"打印时出错:\\n{e}\\n\\n{traceback.format_exc()}")
            else:
                QMessageBox.information(self, "完成", "销货已保存，打印已取消。")
        else:
            QMessageBox.information(self, "完成", "进货已保存！")
        self.accept()'''

if old in content:
    print('FOUND')
    new_content = content.replace(old, new)
    with open('ui/dialogs.py', 'w', encoding='utf-8') as f:
        f.write(new_content)
    print('DONE')
else:
    print('NOT FOUND')