"""Two handles share a single 24-hour dial. Times remain editable as plain text."""

from math import atan2, cos, pi, sin

from PySide6.QtCore import QPointF, QRectF, Qt, QTime
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from .theme import font


class ClockFace(QWidget):
    def __init__(self, page):
        super().__init__()
        self.page = page
        self.setAccessibleName("24-hour interval")
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumHeight(186)
        self.setMaximumHeight(322)
        self.setCursor(Qt.PointingHandCursor)
        self.drag = None

    def seconds(self):
        return [
            widget.time().msecsSinceStartOfDay() / 1000 for widget in (self.page.start, self.page.end)
        ]

    def point(self, seconds, radius):
        theta = seconds * pi / 43200 - pi / 2
        return QPointF(radius * cos(theta), radius * sin(theta))

    def time_at(self, event):
        pos = event.position() - self.rect().center()
        return ((atan2(pos.y(), pos.x()) + pi / 2) * 43200 / pi) % 86400

    def mousePressEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        if (e.position() - self.rect().center()).manhattanLength() < self.height() * 0.17:
            return
        when = self.time_at(e)
        a, b = self.seconds()

        def dist(s):
            return abs((s - when + 43200) % 86400 - 43200)

        self.drag = self.page.start if dist(a) < dist(b) else self.page.end
        self.mouseMoveEvent(e)

    def mouseMoveEvent(self, e):
        if self.drag is None:
            return
        step = 60 if e.modifiers() & Qt.ShiftModifier else 300
        seconds = round(self.time_at(e) / step) * step % 86400
        self.drag.setTime(QTime(0, 0).addSecs(seconds))

    def mouseReleaseEvent(self, e):
        self.drag = None

    def paintEvent(self, event):
        t = self.page.host.theme
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(self.width() / 2, self.height() / 2)
        f = min(self.width(), self.height()) / 300
        p.scale(f, f)
        p.setPen(QPen(QColor("#505651"), 2))
        p.setBrush(QColor("#202523"))
        p.drawEllipse(QPointF(), 144, 144)
        p.setPen(QPen(QColor("#454d49"), 8))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(QPointF(), 121, 121)
        a, b = self.seconds()
        span = (b - a) % 86400
        p.setPen(QPen(QColor(t.dial), 8, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(QRectF(-121, -121, 242, 242), round((90 - a / 240) * 16), round(-span / 240 * 16))
        for tick in range(96):
            seconds = tick * 900
            p.setPen(
                QPen(QColor("#b1bcb5" if tick % 4 == 0 else "#666e67"), 1.5 if tick % 4 == 0 else 0.8)
            )
            p.drawLine(self.point(seconds, 137), self.point(seconds, 130 if tick % 4 == 0 else 134))
            if not tick % 12:
                p.setFont(font(14, 500, True))
                at = self.point(seconds, 99)
                p.setPen(QColor("#e2e5de"))
                p.drawText(QRectF(at.x() - 19, at.y() - 12, 38, 24), Qt.AlignCenter, f"{tick // 4:02}")
        for sec, fill, outline in ((a, "#202523", t.dial), (b, "#ffffff", "#202523")):
            p.setPen(QPen(QColor(outline), 3))
            p.setBrush(QColor(fill))
            p.drawEllipse(self.point(sec, 121), 8, 8)
        p.setFont(font(33, 600, True))
        p.setPen(QColor(t.dial))
        p.drawText(
            QRectF(-80, -31, 160, 48),
            Qt.AlignCenter,
            f"{int(span) // 3600:02}:{int(span) // 60 % 60:02}",
        )
        p.setFont(font(12, 500, True))
        p.setPen(QColor("#ced2ce"))
        p.drawText(
            QRectF(-75, 14, 150, 24),
            Qt.AlignCenter,
            f"+{self.page.days.value()} DAYS"
            if self.page.days.value()
            else "OVERNIGHT"
            if b < a
            else "SAME DAY",
        )
        p.end()
