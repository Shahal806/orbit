import calendar
from datetime import date

from PySide6.QtCore import QDate, QPointF, QRectF, QSignalBlocker, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QAbstractButton, QBoxLayout, QGridLayout, QSizePolicy, QWidget

from ..dates import distance
from .common import DayEdit, Page, box, button, label, line, menu, row
from .dial import YearDial
from .icons import IconButton
from .readout import Readout
from .theme import font


class Cell(QAbstractButton):
    choose = Signal(object)

    def __init__(self, host):
        super().__init__()
        self.host = host
        self.day = None
        self.marked = False
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumSize(29, 30)
        self.setCursor(Qt.PointingHandCursor)
        self.clicked.connect(lambda: self.choose.emit(self.day))
        self.setMouseTracking(True)

    def bind(self, day, marks):
        self.day = day
        self.marked = day in marks
        self.setEnabled(day is not None)
        selected = day == self.host.cursor.day
        self.setFocusPolicy(Qt.StrongFocus if selected else Qt.ClickFocus)
        name = day.strftime("%A %d %B %Y") if day else ""
        if self.marked:
            name += " · Notes"
        self.setAccessibleName(name)
        self.update()

    def enterEvent(self, e):
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self.update()
        super().leaveEvent(e)

    def keyPressEvent(self, e):
        steps = {Qt.Key_Left: -1, Qt.Key_Right: 1, Qt.Key_Up: -7, Qt.Key_Down: 7}
        if e.key() in steps:
            self.host.cursor.move(steps[e.key()])
            self.host.calendar.refresh(focus=True)
        else:
            super().keyPressEvent(e)

    def paintEvent(self, e):
        if not self.day:
            return
        t = self.host.theme
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(self.width() / 2, self.height() / 2)
        r = min(18, self.height() / 2 - 1, self.width() / 2 - 1)
        selected = self.day == self.host.cursor.day
        today = self.day == date.today()
        p.setBrush(QColor(t.accent if selected else t.hover if self.underMouse() else t.paper))
        p.setPen(QPen(QColor(t.edge), 1.4) if today or selected else Qt.NoPen)
        p.drawEllipse(QPointF(), r, r)
        if self.hasFocus():
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(t.on_accent if selected else t.ink), 1, Qt.DotLine))
            p.drawEllipse(QPointF(), r - 2, r - 2)
        p.setPen(QColor(t.on_accent if selected else t.muted if self.day.weekday() > 4 else t.ink))
        p.setFont(font(13 if self.height() < 27 else 15, 600 if selected or today else 500))
        p.drawText(QRectF(-16, -13 if self.marked else -12, 32, 24), Qt.AlignCenter, str(self.day.day))
        if self.marked:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(t.on_accent if selected else t.edge))
            p.drawEllipse(QPointF(0, r - 4), 2, 2)
        p.end()


class CalendarPage(Page):
    def __init__(self, host):
        super().__init__(host, 0, 0)
        self.is_wide = False
        self.machine = QWidget()
        self.machine.setObjectName("instrument")
        self.dial = YearDial(host)
        self.dial.picked.connect(self.pick_year)
        box(self.machine, (0, 6, 0, 6)).addWidget(self.dial)
        self.layout_box.addWidget(self.machine)
        self.sheet = QWidget()
        panel = box(self.sheet, (17, 9, 17, 14), 7)
        self.layout_box.addWidget(self.sheet)
        self.month = button("", self.pick_month, "flat", 36)
        self.month.setFont(font(17, 600))
        self.today = button("Today", self.jump_today, "soft", 33)
        panel.addLayout(
            row(
                self.month,
                None,
                self.today,
                IconButton("back", "Previous month", lambda: self.turn(-1), 32),
                IconButton("next", "Next month", lambda: self.turn(1), 32),
                spacing=5,
            )
        )
        grid = QGridLayout()
        grid.setSpacing(0)
        for i, weekday in enumerate(("MO", "TU", "WE", "TH", "FR", "SA", "SU")):
            title = label(weekday, "caption")
            title.setFixedHeight(24)
            title.setAlignment(Qt.AlignCenter)
            grid.addWidget(title, 0, i)
            grid.setColumnStretch(i, 1)
        self.cells = []
        for i in range(42):
            c = Cell(host)
            c.choose.connect(self.select)
            self.cells.append(c)
            grid.addWidget(c, i // 7 + 1, i % 7)
        self.grid = grid
        panel.addLayout(grid, 1)
        self.reading = Readout(host)
        self.reading.clicked.connect(self.view_span)
        panel.addWidget(self.reading)
        panel.addWidget(line())
        self.compare = DayEdit("Compare with", host.anchor)
        self.compare.dateChanged.connect(self.update_anchor)
        self.elapsed = label("", "heading")
        self.elapsed.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.detail = label("", "muted")
        self.detail.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        left = box(spacing=4)
        self.compare_caption = label("COMPARE WITH", "caption")
        left.addWidget(self.compare_caption)
        left.addWidget(self.compare)
        left.setStretch(1, 1)
        right = box(spacing=4)
        right.addWidget(self.elapsed)
        right.addWidget(self.detail)
        comparison = row(left, IconButton("swap", "Swap dates", self.swap, 32), right, spacing=6)
        comparison.setStretch(0, 1)
        comparison.setStretch(2, 1)
        panel.addLayout(comparison)
        self.trace = button("History", self.history, "soft", 38)
        self.note = button("Add note", self.open_notes, "soft", 38)
        panel.addSpacing(2)
        panel.addLayout(row((self.trace, 1), (self.note, 1), spacing=12))
        self.marks = {}
        self.refresh()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.adapt()

    def adapt(self):
        wide = self.width() >= 740
        if wide != self.is_wide:
            self.is_wide = wide
            self.layout_box.setDirection(QBoxLayout.LeftToRight if wide else QBoxLayout.TopToBottom)
            self.layout_box.setStretch(0, 1 if wide else 0)
            self.layout_box.setStretch(1, 1)
        # Reserve room for six weeks even when the selected month has five.
        # The history strip occupies 58px plus the normal 7px panel gap.
        available = self.host.height() - self.host.header.height()
        reserve = 402 + (65 if self.reading.trace else 0)
        dial_room = available - reserve
        compact = not wide and dial_room < 228
        tight = available < reserve + (0 if wide else 86)
        self.compare_caption.setVisible(not tight)
        self.detail.setVisible(not tight)
        panel = self.sheet.layout()
        panel.setContentsMargins(*((12, 2, 12, 4) if tight else (17, 9, 17, 14)))
        panel.setSpacing(1 if tight else 7)
        for cell in self.cells:
            cell.setMinimumHeight(23 if tight else 30)
        for action in (self.trace, self.note):
            action.setMinimumHeight(31 if tight else 38)
        self.dial.compact = compact
        self.dial.setMinimumHeight(64 if compact else 210)
        if compact:
            self.machine.setFixedHeight(77 if tight else 86)
        elif wide:
            self.machine.setMinimumHeight(310)
            self.machine.setMaximumHeight(16777215)
        else:
            self.machine.setFixedHeight(
                max(
                    228,
                    min(
                        332,
                        dial_room,
                        int(self.host.height() * 0.385) - (53 if self.reading.trace else 0),
                        self.width() - 12,
                    ),
                )
            )

    def turn(self, amount):
        self.host.cursor.turn(amount)
        self.refresh()

    def pick_month(self):
        current = self.host.cursor.day.month
        menu(
            self.month,
            [
                (calendar.month_name[i], lambda checked=False, n=i: self.turn(n - current))
                for i in range(1, 13)
            ],
        )

    def pick_year(self, y):
        self.turn((y - self.host.cursor.day.year) * 12)

    def jump_today(self):
        self.select(date.today())

    def select(self, d):
        self.host.cursor.select(d)
        self.refresh()

    def update_anchor(self, value):
        self.host.anchor = value.toPython()
        self.refresh()

    def swap(self):
        day = self.host.cursor.day
        self.host.cursor.select(self.host.anchor)
        self.host.anchor = day
        self.refresh()

    def history(self):
        self.host.show_tool(6)
        if self.reading.trace and self.reading.entry["id"] == self.host.history.series.currentData():
            self.host.history.set_span(self.host.anchor, self.host.cursor.day)
        else:
            self.host.history.select_day(self.host.cursor.day)

    def open_notes(self):
        self.host.open_day_notes(self.host.cursor.day)

    def load_readout(self):
        pinned = self.store.get("wheel_series")
        entry = next((e for e in self.store.series() if e["id"] == pinned), None)
        self.reading.bind(entry, self.store.trace(pinned) if entry else None)

    def view_span(self):
        track = self.reading.entry["id"]
        self.host.show_tool(6)
        if self.host.history.series.currentData() != track:
            self.host.history.reload(track)
        self.host.history.set_span(self.host.anchor, self.host.cursor.day)

    def shown(self):
        self.load_readout()
        self.marks = self.store.marks()
        self.refresh()
        self.adapt()

    def refresh(self, focus=False):
        day = self.host.cursor.day
        self.dial.anniversaries = {
            d.year for d in self.marks if (d.month, d.day) == (day.month, day.day)
        }
        self.reading.follow(day, self.host.anchor)
        self.dial.update()
        self.month.setText(day.strftime("%B") + "  ▾")
        self.dial.setAccessibleName(day.strftime("%A, %d %B %Y"))
        first, count = calendar.monthrange(day.year, day.month)
        visible = max(35, (first + count + 6) // 7 * 7)
        for i, c in enumerate(self.cells):
            d = i - first + 1
            val = day.replace(day=d) if 1 <= d <= count else None
            c.setVisible(i < visible)
            c.bind(val, self.marks)
            if val == day and focus:
                c.setFocus()
        with QSignalBlocker(self.compare):
            self.compare.setDate(QDate(self.host.anchor))
        delta = abs((day - self.host.anchor).days)
        self.elapsed.setText(f"{delta:,} day" + ("s" if delta != 1 else ""))
        y, m, d = distance(day, self.host.anchor)
        self.detail.setText(f"{y}y  {m}m  {d}d")
        total = self.marks.get(day, 0)
        self.note.setText("Add note" if not total else f"Notes ({total})")
