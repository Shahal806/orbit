"""Mechanical year selector. A complete turn advances sixty years."""

import calendar
from datetime import date
from math import atan2, cos, hypot, pi, sin

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPen, QPolygonF, QRadialGradient
from PySide6.QtWidgets import QInputDialog, QSizePolicy, QWidget

from ..dates import FIRST, LAST
from .theme import font


class YearDial(QWidget):
    picked = Signal(int)

    def __init__(self, host):
        super().__init__()
        self.host = host
        self.drag = None
        self.rotation = 0
        self.wheel_steps = 0
        self.anniversaries = set()
        self.setAccessibleName("Year dial")
        self.setAccessibleDescription(
            "Use the arrow keys to turn one year, Page Up or Down for ten years, Enter to edit."
        )
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMinimumHeight(210)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMouseTracking(True)

    @property
    def day(self):
        return self.host.cursor.day

    def sizeHint(self):
        return QSize(270, 270)

    def scale(self):
        return min(self.width(), self.height()) / 312

    def set_year(self, year):
        year = max(FIRST.year, min(LAST.year, year))
        if year != self.day.year:
            self.picked.emit(year)
        self.update()

    def edit(self):
        year, ok = QInputDialog.getInt(self, "Orbit", "Year", self.day.year, FIRST.year, LAST.year, 1)
        if ok:
            self.set_year(year)

    def normalized(self, event):
        x = (event.position().x() - self.width() / 2) / self.scale()
        y = (event.position().y() - self.height() / 2) / self.scale()
        return x, y, hypot(x, y)

    def keyPressEvent(self, e):
        by = {
            Qt.Key_Left: -1,
            Qt.Key_Right: 1,
            Qt.Key_Up: 1,
            Qt.Key_Down: -1,
            Qt.Key_PageUp: 10,
            Qt.Key_PageDown: -10,
        }
        if e.key() in by:
            self.set_year(self.day.year + by[e.key()])
        elif e.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.edit()
        elif e.key() == Qt.Key_Home:
            self.set_year(date.today().year)
        else:
            super().keyPressEvent(e)

    def wheelEvent(self, e):
        self.wheel_steps += e.angleDelta().y()
        steps = int(self.wheel_steps / 120)
        if steps:
            self.wheel_steps -= steps * 120
            self.set_year(self.day.year + steps * (10 if e.modifiers() & Qt.ShiftModifier else 1))
        e.accept()

    def mousePressEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        x, y, r = self.normalized(e)
        if 98 < r <= 151:
            self.drag = atan2(y, x)
            self.first_angle = self.drag
            self.travel = 0
            self.rotation = 0
            self.setCursor(Qt.ClosedHandCursor)
        elif abs(y - 29) < 20 and 45 < abs(x) < 90:
            self.set_year(self.day.year + (1 if x > 0 else -1))
        elif r < 90:
            self.edit()

    def mouseMoveEvent(self, e):
        x, y, r = self.normalized(e)
        if self.drag is None:
            self.setCursor(
                Qt.OpenHandCursor
                if 98 < r <= 151
                else Qt.PointingHandCursor
                if r < 90
                else Qt.ArrowCursor
            )
            return
        if r < 55:
            return
        now = atan2(y, x)
        delta = now - self.drag
        self.drag = now
        steps = atan2(sin(delta), cos(delta)) * 30 / pi
        self.travel += abs(steps)
        self.rotation += steps
        snapped = round(self.rotation)
        self.rotation -= snapped
        self.set_year(self.day.year + snapped)

    def mouseReleaseEvent(self, e):
        if self.drag is None:
            return
        if self.travel < 0.45:
            offset = round(((-self.first_angle - pi / 2) * 30 / pi + 30) % 60 - 30)
            self.set_year(self.day.year + offset)
        self.drag = None
        self.rotation = 0
        self.setCursor(Qt.OpenHandCursor)
        self.update()

    def paintEvent(self, e):
        day = self.day
        t = self.host.theme
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(self.width() / 2, self.height() / 2)
        p.scale(self.scale(), self.scale())

        def disc(radius, brush, pen=None):
            p.setPen(pen if pen else Qt.NoPen)
            p.setBrush(brush)
            p.drawEllipse(QPointF(), radius, radius)

        def tick(y1, y2, col, width=1):
            p.setPen(QPen(QColor(col), width, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(0, -y1), QPointF(0, -y2))

        def write(rect, s, size, color, weight=500, mono=False):
            p.setFont(font(size, weight, mono))
            p.setPen(QColor(color))
            p.drawText(QRectF(*rect), Qt.AlignCenter, s)

        # Shallow recess, machined rim, inset face. Keep text horizontal at the center.
        edge = QLinearGradient(0, -150, 0, 150)
        edge.setColorAt(0, QColor("#85847d" if not t.dark else "#090b0a"))
        edge.setColorAt(1, QColor("#fffef9" if not t.dark else "#575c5a"))
        disc(150, edge)
        if self.hasFocus():
            disc(152, Qt.NoBrush, QPen(QColor(t.edge), 2))
        outer = QLinearGradient(-45, -146, 50, 145)
        outer.setColorAt(0, QColor("#404443"))
        outer.setColorAt(0.26, QColor("#292d2c"))
        outer.setColorAt(1, QColor("#171a1a"))
        disc(146, outer, QPen(QColor("#101312"), 1.5))
        disc(143, Qt.NoBrush, QPen(QColor("#525652"), 0.7))
        for offset in range(-30, 30):
            year = day.year + offset
            p.save()
            p.rotate(6 * (self.rotation - offset))
            if FIRST.year <= year <= LAST.year:
                major = year % 5 == 0
                tick(
                    139,
                    128 if major else 134,
                    t.dial if offset == 0 else "#dadcd2" if major else "#969c96",
                    1.6 if major else 1,
                )
                if year in self.anniversaries:
                    p.setPen(Qt.NoPen)
                    p.setBrush(QColor(t.dial))
                    p.drawEllipse(QPointF(0, -106), 2.3, 2.3)
                if major:
                    p.translate(0, -117)
                    if abs(offset) > 15:
                        p.rotate(180)
                    write(
                        (-23, -9, 46, 18),
                        str(year),
                        11,
                        t.dial if year == day.year else "#e0e1d9",
                        500,
                        True,
                    )
            p.restore()
        p.setBrush(QColor(t.dial))
        p.setPen(Qt.NoPen)
        p.drawPolygon(QPolygonF([QPointF(-5, -145), QPointF(5, -145), QPointF(0, -133)]))
        disc(100, QColor("#131615"), QPen(QColor("#484c49"), 1))
        face = QRadialGradient(-30, -75, 187)
        face.setColorAt(0, QColor("#353a38"))
        face.setColorAt(1, QColor("#1c201f"))
        disc(96, face, QPen(QColor("#454a48"), 1))
        write((-84, -67, 168, 23), day.strftime("%d %b").upper(), 14, "#c4cac3", 500, True)
        weekday = calendar.day_name[day.weekday()]
        write((-96, -44, 192, 45), weekday, 27 if len(weekday) > 8 else 30, "#fafbf5", 600)
        write((-53, 6, 106, 43), str(day.year), 32, t.dial, 600, True)
        for s in (-1, 1):
            p.setPen(QPen(QColor("#545955"), 1))
            p.setBrush(QColor("#373c3a"))
            p.drawEllipse(QPointF(s * 65, 28), 14, 14)
            p.setPen(QPen(QColor("#f5f5ed"), 1.6, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(s * 65 - 5, 28), QPointF(s * 65 + 5, 28))
            if s > 0:
                p.drawLine(QPointF(65, 23), QPointF(65, 33))
        write(
            (-78, 50, 156, 20),
            "LEAP YEAR" if calendar.isleap(day.year) else "COMMON YEAR",
            11,
            "#bdc4bf",
            500,
            True,
        )
        p.end()
