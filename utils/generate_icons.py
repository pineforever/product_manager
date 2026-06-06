"""
生成软件图标 - 使用 PyQt6 绘制
"""
import sys, os
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QPixmap, QPainter, QPen, QBrush, QColor, QLinearGradient
from PyQt6.QtCore import Qt

def make_icon(size):
    pix = QPixmap(size, size)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)

    # 背景渐变圆
    g = QLinearGradient(0, 0, size, size)
    g.setColorAt(0, QColor("#4A90D9"))
    g.setColorAt(1, QColor("#2C5F8A"))
    p.setBrush(QBrush(g))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawEllipse(0, 0, size, size)

    # 购物袋
    p.setBrush(QBrush(QColor("#FFFFFF")))
    p.setPen(QPen(QColor("#FFFFFF"), max(1, size//32)))
    cx = size // 2
    bw = int(size * 0.5); bh = int(size * 0.38)
    bx = cx - bw // 2; by = int(size * 0.3)
    p.drawRoundedRect(bx, by, bw, bh, max(2, size//16), max(2, size//16))

    # 袋口
    p.setBrush(QBrush(QColor("#E8F4FC")))
    p.drawRoundedRect(bx - 3, by - 8, bw + 6, 14, 3, 3)

    # 把手
    p.setPen(QPen(QColor("#FFFFFF"), max(2, size//16)))
    p.setBrush(Qt.BrushStyle.NoBrush)
    hr = size // 5
    p.drawArc(cx - hr, by - hr - 4, hr * 2, hr, 0, 180 * 16)

    # 格子
    p.setBrush(QBrush(QColor("#4A90D9")))
    p.setPen(Qt.PenStyle.NoPen)
    cs = max(3, size // 11)
    sx = cx - int(cs * 1.5 + 2)
    sy = by + int(bh * 0.22)
    for r in range(3):
        for c in range(3):
            p.drawRect(int(sx + c * (cs + 2)), int(sy + r * (cs + 2)), cs, cs)

    p.end()
    return pix

if __name__ == "__main__":
    app = QApplication(sys.argv)
    out = os.path.join(os.path.dirname(__file__), "..", "resources", "icons")
    os.makedirs(out, exist_ok=True)

    for name, size in [("logo.png", 256), ("app_icon.png", 64), ("tray_icon.png", 32)]:
        pix = make_icon(size)
        pix.save(os.path.join(out, name))
        print(f"Saved {name} ({size}x{size})")

    print("Done.")