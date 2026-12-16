"""A selected measurement can follow the calendar wheel without opening another window."""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QAbstractButton, QSizePolicy

from ..maths import display
from .theme import font


class Readout(QAbstractButton):
    """Mini overview of the entire series. Mark the selected and comparison observations."""

    def __init__(self, host):
        super().__init__()
        self.host = host
        self.setFixedHeight(58)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("Compare these readings in History")
        self.setVisible(False)
        self.trace = None
        self.day = None

    def bind(self, entry, trace):
        self.setVisible(bool(entry and trace.points))
        if not entry or not trace.points:
            self.trace = None
            return
        self.trace = trace
        self.entry = entry
        self.samples = trace.outline(130)
        values = [v for _, v in self.samples]
        self.lo, self.hi = min(values), max(values)

    def follow(self, day, anchor):
        if not self.trace:
            return
        self.day = day
        self.anchor = anchor
        point = self.trace.at(day)
        self.caption = self.entry["name"]
        self.value = "No earlier reading"
        if point:
            actual, v = point
            if actual != day:
                self.caption = f"{actual:%d %b %Y}  ·  " + self.caption
            self.value = f"{display(v, 9)} {self.entry['unit']}".strip()
            change = self.trace.compare(anchor, day)
            if change and change.start != change.end and change.percent is not None:
                sign = "+" if change.percent > 0 else ""
                self.value += f"    {sign}{display(change.percent, 4)}%"
        self.setAccessibleName(f"{self.caption} · {self.value}")
        self.update()

    def paintEvent(self, e):
        if not self.trace or not self.day:
            return
        t = self.host.theme
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(QColor(t.hover if self.underMouse() else t.raised))
        p.setPen(QPen(QColor(t.edge if self.hasFocus() else t.line), 1))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 9, 9)
        w = self.width()
        width = min(130, int(w * 0.31))
        for y, text, size, weight, ink in [
            (7, self.caption, 12, 500, t.muted),
            (26, self.value, 15, 600, t.ink),
        ]:
            p.setFont(font(size, weight))
            p.setPen(QColor(ink))
            rect = QRectF(12, y, w - width - 35, 21)
            p.drawText(
                rect,
                Qt.AlignLeft | Qt.AlignVCenter,
                p.fontMetrics().elidedText(text, Qt.ElideRight, int(rect.width())),
            )
        start, end = self.trace.dates[0], self.trace.dates[-1]

        def xy(day, v):
            dx = (day - start).days / (end - start).days if start < end else 0.5
            dy = float((v - self.lo) / (self.hi - self.lo)) if self.lo < self.hi else 0.5
            return QPointF(w - width - 14 + width * dx, 44 - 30 * dy)

        path = QPainterPath()
        path.moveTo(xy(*self.samples[0]))
        for d, v in self.samples[1:]:
            path.lineTo(xy(d, v))
        p.setPen(QPen(QColor(t.muted), 1.4))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
        for day, c in [(self.anchor, t.ink), (self.day, t.accent)]:
            data = self.trace.at(day)
            if data:
                p.setPen(QPen(QColor(t.ink), 1))
                p.setBrush(QColor(c))
                p.drawEllipse(xy(*data), 4, 4)
        p.end()
