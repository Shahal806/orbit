"""Original 24-unit line symbols. All tool buttons have text alternatives."""

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QToolButton

PATHS = {
    "calendar": "M4 5h16v16H4zM4 10h16M8 3v4m8-4v4M8 14h2m4 0h2m-8 3h2",
    "calculator": "M5 3h14v18H5zM8 7h8M9 12h.2m5.8 0h.2M9 16h.2m5.8 0h.2",
    "scientific": "M3 12h18M12 3v18M3 18Q7 3 12 12T21 6",
    "units": "M2 9l7-7 13 13-7 7zM6 6l3 3m1 1 2-2m1 5 3-3m0 6 2-2",
    "time": "M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0M12 6v6l4 2",
    "formulas": "M3 20q4 2 5-4l2-10q1-4 5-3M5 10h8m1 3 7 7m-7 0 7-7",
    "history": "M3 4v16h18M6 15l5-6 4 3 6-7",
    "notes": "M5 3h14v13l-5 5H5zM14 21v-5h5M8 8h8M8 12h5",
    "pin": "M7 3h10M8 3v7l-3 4v1h14v-1l-3-4V3M12 15v6",
    "moon": "M20 15a9 9 0 0 1-11-11a9 9 0 1 0 11 11z",
    "sun": "M12 7a5 5 0 1 0 0 10 5 5 0 1 0 0-10M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M19 5l-1.5 1.5m-11 11L5 19",
    "add": "M12 5v14M5 12h14",
    "back": "M15 5l-7 7 7 7",
    "next": "M9 5l7 7-7 7",
    "down": "M6 9l6 6 6-6",
    "more": "M5 12h.5M12 12h.5M19 12h.5",
    "swap": "M3 8h17l-4-4M21 16H4l4 4",
    "copy": "M8 8h12v13H8zM16 5V3H4v14h1",
    "close": "M5 5l14 14M19 5L5 19",
    "save": "M5 3h12l3 3v15H4V3zM8 3v6h8V3M8 21v-7h8v7",
    "refresh": "M20 9A8 8 0 1 0 20 15M20 4v5h-5",
    "edit": "M4 16L17 3l4 4-13 13-5 1zM14 6l4 4",
    "delete": "M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7",
    "clip": "M15 4h-6v4h6zM9 5H5v16h14V5h-4M8 14h8m-4-4v8",
    "marker": "M4 4h16v16L12 15 4 20Z",
    "exit": "M6 6l12 12M18 6L6 18",
    "tape": "M4 3h16v18l-4-2-4 2-4-2-4 2zM8 8h8M8 12h6",
    "check": "M4 12l5 5 11-11",
    "upload": "M5 15v5h14v-5M12 3v12M7 8l5-5 5 5",
    "download": "M5 15v5h14v-5M12 3v12M7 10l5 5 5-5",
}


def icon(key, color, side=20):
    pix = QPixmap(side * 2, side * 2)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="{PATHS[key]}" stroke="{color}" stroke-width="{3.1 if key == "more" else 1.8}" stroke-linecap="round" stroke-linejoin="round" fill="none"/></svg>'
    QSvgRenderer(svg.encode()).render(p)
    p.end()
    pix.setDevicePixelRatio(2)
    return QIcon(pix)


def emblem(accent, ink, size=128, solid=False):
    pix = QPixmap(size, size)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(size / 100, size / 100)
    if solid:
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#202523"))
        p.drawRoundedRect(QRectF(0, 0, 100, 100), 22, 22)
        p.setBrush(Qt.NoBrush)
        p.translate(8, 8)
        p.scale(0.84, 0.84)
    p.setPen(QPen(QColor(ink), 9))
    p.drawEllipse(QRectF(15, 15, 70, 70))
    p.translate(50, 50)
    p.rotate(-39)
    p.setPen(QPen(QColor(accent), 6))
    p.drawEllipse(QRectF(-51, -14, 102, 28))
    p.end()
    return pix


class IconButton(QToolButton):
    def __init__(self, key, description, slot=None, side=36):
        super().__init__()
        self.key = key
        self.description = description
        self.setAccessibleName(description)
        self.setToolTip(description)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(side, side)
        self.setIconSize(QSize(20, 20))
        self.theme = None
        if slot:
            self.clicked.connect(slot)
        self.toggled.connect(self.recolor)

    def recolor(self):
        if self.theme:
            self.refresh(self.theme)

    def refresh(self, t):
        self.theme = t
        if self.key == "swatch":
            pix = QPixmap(44, 44)
            pix.fill(Qt.transparent)
            p = QPainter(pix)
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(QPen(QColor(t.edge), 2))
            p.setBrush(QColor(t.accent))
            p.drawEllipse(QRectF(2, 2, 40, 40))
            p.end()
            pix.setDevicePixelRatio(2)
            self.setIcon(QIcon(pix))
        else:
            self.setIcon(icon(self.key, t.on_accent if self.isChecked() else t.ink))
