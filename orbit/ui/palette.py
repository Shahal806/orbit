"""A continuous HSV field with no named color presets."""

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import QWidget

from ..files import ACCENT, palette, pretty
from .common import Dialog, button, field, label, load_dialog, row, save_dialog


class Spectrum(QWidget):
    changed = Signal()

    def __init__(self):
        super().__init__()
        self.setFixedHeight(202)
        self.hue = 0
        self.s = 1
        self.v = 1
        self.mode = None
        self.setCursor(Qt.CrossCursor)
        self.setAccessibleName("Saturation, brightness and hue")
        self.setFocusPolicy(Qt.StrongFocus)

    def color(self):
        return QColor.fromHsvF(self.hue % 1, self.s, self.v).name().upper()

    def set_color(self, value):
        h, s, v, _ = QColor(value).getHsvF()
        if h >= 0:
            self.hue = h
        self.s, self.v = s, v
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w = self.width() - 12
        ramp = QLinearGradient(6, 0, w + 6, 0)
        ramp.setColorAt(0, QColor("white"))
        ramp.setColorAt(1, QColor.fromHsvF(self.hue % 1, 1, 1))
        rect = QRectF(6, 6, w, 152)
        p.fillRect(rect, ramp)
        shade = QLinearGradient(0, 6, 0, 158)
        shade.setColorAt(0, QColor(0, 0, 0, 0))
        shade.setColorAt(1, QColor(0, 0, 0))
        p.fillRect(rect, shade)
        rainbow = QLinearGradient(6, 0, w + 6, 0)
        for i in range(7):
            rainbow.setColorAt(i / 6, QColor.fromHsvF((i / 6) % 1, 1, 1))
        p.fillRect(QRectF(6, 176, w, 18), rainbow)
        for center in (QPointF(6 + self.s * w, 6 + 152 * (1 - self.v)), QPointF(6 + self.hue * w, 185)):
            p.setPen(QPen(QColor(0, 0, 0, 160), 4))
            p.drawEllipse(center, 6, 6)
            p.setPen(QPen(QColor("white"), 2))
            p.drawEllipse(center, 6, 6)
        if self.hasFocus():
            p.setPen(QPen(self.palette().text().color(), 1, Qt.DotLine))
            p.drawRect(self.rect().adjusted(1, 1, -1, -1))

    def mousePressEvent(self, e):
        self.mode = "hue" if e.position().y() > 167 else "sv"
        self.mouseMoveEvent(e)

    def mouseMoveEvent(self, e):
        if not self.mode:
            return
        f = min(1, max(0, (e.position().x() - 6) / (self.width() - 12)))
        if self.mode == "hue":
            self.hue = f
        else:
            self.s = f
            self.v = min(1, max(0, 1 - (e.position().y() - 6) / 152))
        self.update()
        self.changed.emit()

    def mouseReleaseEvent(self, e):
        self.mode = None

    def keyPressEvent(self, e):
        k = e.key()
        if k not in (Qt.Key_Up, Qt.Key_Down, Qt.Key_Left, Qt.Key_Right):
            return super().keyPressEvent(e)
        d = 0.01 if k in (Qt.Key_Up, Qt.Key_Right) else -0.01
        if e.modifiers() & Qt.ShiftModifier:
            self.hue = (self.hue + d) % 1
        elif k in (Qt.Key_Left, Qt.Key_Right):
            self.s = max(0, min(1, self.s + d))
        else:
            self.v = max(0, min(1, self.v + d))
        self.update()
        self.changed.emit()


class PaletteDialog(Dialog):
    def __init__(self, host):
        super().__init__(host, "Orbit · Palette")
        self.spectrum = Spectrum()
        self.code = field("#RRGGBB", limit=7)
        self.chip = label()
        self.chip.setFixedSize(38, 38)
        self.layout_box.addWidget(self.spectrum)
        self.layout_box.addLayout(
            row(self.chip, (self.code, 1), button("Reset", lambda: self.set_color(ACCENT), "flat"))
        )
        self.layout_box.addLayout(
            row(button("Import JSON", self.read), button("Export JSON", self.export))
        )
        self.err = label("", "error")
        self.layout_box.addWidget(self.err)
        self.finish("Apply")
        self.code.textEdited.connect(self.edited)
        self.spectrum.changed.connect(lambda: self.paint_chip(self.spectrum.color()))
        self.set_color(host.theme.accent)

    def paint_chip(self, color):
        self.chip.setStyleSheet(
            f"background:{color};border:1px solid {self.host.theme.line};border-radius:19px;"
        )
        self.code.setText(color)
        self.err.clear()

    def set_color(self, color):
        self.spectrum.set_color(color)
        self.paint_chip(color)

    def edited(self, text):
        try:
            self.set_color(palette(pretty(accent=text)))
        except ValueError:
            self.err.setText("Expected #RRGGBB")

    def read(self):
        load_dialog(self, "Palette (*.json)", lambda text, _: self.set_color(palette(text)), 4096)

    def value(self):
        try:
            return palette(pretty(accent=self.code.text()))
        except ValueError:
            self.err.setText("Expected #RRGGBB")
            return None

    def export(self):
        if color := self.value():
            save_dialog(self, "Orbit-palette.json", pretty(accent=color))

    def accept(self):
        if self.value():
            super().accept()
