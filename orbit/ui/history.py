"""Interoperate with user-supplied time series. Nothing connects until a feed is chosen."""

from bisect import bisect_left
from datetime import date, datetime

from PySide6.QtCore import QDate, QPointF, QRectF, QSignalBlocker, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import QDialog, QFileDialog, QSizePolicy, QWidget

from ..dates import shift_months
from ..files import read_text
from ..maths import display, number
from ..series import MAX_BYTES, Trace, csv_text, read_csv
from .common import (
    DayEdit,
    Dialog,
    Page,
    box,
    button,
    choice,
    confirm,
    field,
    label,
    line,
    menu,
    row,
    save_dialog,
)
from .icons import IconButton
from .theme import font


class Chart(QWidget):
    """The overview stays fixed as the two endpoints move across it."""

    scrubbed = Signal(object)

    def __init__(self, host):
        super().__init__()
        self.host = host
        self.trace = Trace([])
        self.left = self.right = None
        self.setMinimumHeight(157)
        self.setMaximumHeight(300)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setAccessibleName("Observation chart. Arrow keys select a date.")
        self.setFocusPolicy(Qt.StrongFocus)
        self.setCursor(Qt.CrossCursor)
        self.setMouseTracking(True)
        self.hover = None
        self.cache = None

    def bind(self, trace):
        self.trace = trace
        self.cache = None
        self.hover = None
        self.update()

    def nearest(self, x):
        dates = self.trace.dates
        if not dates:
            return None
        ratio = min(1, max(0, (x - 15) / max(1, self.width() - 30)))
        ordinal = dates[0].toordinal() + round(ratio * (dates[-1] - dates[0]).days)
        d = date.fromordinal(ordinal)
        i = bisect_left(dates, d)
        if i and (i == len(dates) or d - dates[i - 1] < dates[i] - d):
            i -= 1
        return dates[i]

    def keyPressEvent(self, e):
        dates = self.trace.dates
        if dates and e.key() in (Qt.Key_Left, Qt.Key_Right):
            i = bisect_left(dates, self.left or dates[0])
            i = max(0, min(len(dates) - 1, i + (1 if e.key() == Qt.Key_Right else -1)))
            self.scrubbed.emit(dates[i])
        else:
            super().keyPressEvent(e)

    def mouseMoveEvent(self, e):
        self.hover = self.nearest(e.position().x())
        if self.hover and e.buttons() & Qt.LeftButton:
            self.scrubbed.emit(self.hover)
        self.update()

    def leaveEvent(self, e):
        self.hover = None
        self.update()

    def mousePressEvent(self, e):
        self.mouseMoveEvent(e)

    def paintEvent(self, event):
        t = self.host.theme
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(t.edge), 2) if self.hasFocus() else Qt.NoPen)
        p.setBrush(QColor("#202523"))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 12, 12)
        w, h = self.width(), self.height()
        dates = self.trace.dates
        if not dates:
            p.setPen(QColor("#e8e9e3"))
            p.drawText(self.rect(), Qt.AlignCenter, "No observations")
            p.end()
            return
        if not self.cache or self.cache[0] != w:
            samples = self.trace.outline(w)
            ys = [amount for _, amount in samples]
            self.cache = w, samples, min(ys), max(ys)
        _, samples, lo, hi = self.cache
        span = (dates[-1] - dates[0]).days

        def x(day):
            return 15 + (w - 30) * (day - dates[0]).days / span if span else w / 2

        def y(value):
            return h / 2 if lo == hi else h - 31 - (h - 69) * float((value - lo) / (hi - lo))

        p.setPen(QPen(QColor("#404744"), 1, Qt.DotLine))
        for j in range(3):
            baseline = 38 + (h - 69) * j / 2
            p.drawLine(QPointF(15, baseline), QPointF(w - 15, baseline))
        path = QPainterPath()
        for i, (day, value) in enumerate(samples):
            point = QPointF(x(day), y(value))
            if i == 0:
                path.moveTo(point)
            else:
                path.lineTo(point)
        fill = QPainterPath(path)
        fill.lineTo(x(dates[-1]), h - 30)
        fill.lineTo(x(dates[0]), h - 30)
        fill.closeSubpath()
        gradient = QLinearGradient(0, 32, 0, h - 30)
        tint = QColor(t.dial)
        tint.setAlpha(78)
        gradient.setColorAt(0, tint)
        tint.setAlpha(3)
        gradient.setColorAt(1, tint)
        p.fillPath(fill, gradient)
        p.setPen(QPen(QColor(t.dial), 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
        for day in (self.left, self.right, self.hover):
            if day is None:
                continue
            point = self.trace.at(day)
            if not point:
                continue
            d, v = point
            color = QColor("#ffffff" if day != self.left else t.dial)
            p.setPen(QPen(color, 1))
            p.drawLine(QPointF(x(d), 32), QPointF(x(d), h - 28))
            p.setPen(QPen(QColor("#202523"), 2))
            p.setBrush(color)
            p.drawEllipse(QPointF(x(d), y(v)), 5.5, 5.5)
        p.setPen(QColor("#d9deda"))
        p.setFont(font(12, 500, True))
        p.drawText(QRectF(14, h - 24, w - 28, 20), Qt.AlignLeft, dates[0].isoformat())
        p.drawText(QRectF(14, h - 24, w - 28, 20), Qt.AlignRight, dates[-1].isoformat())
        if self.hover:
            description = f"{self.hover.isoformat()}    {display(self.trace.at(self.hover)[1], 11)}"
        else:
            description = f"{len(dates):,}  /  {display(lo, 6)} — {display(hi, 6)}"
        p.drawText(
            QRectF(14, 7, w - 28, 20),
            Qt.AlignLeft,
            p.fontMetrics().elidedText(description, Qt.ElideRight, w - 30),
        )
        p.end()


class AddSeries(Dialog):
    def __init__(self, host):
        super().__init__(host, "New history")
        self.name = field("Series name", limit=64)
        self.unit = field("Unit (optional)", limit=24)
        self.kind = choice("Source", ["Enter values", "CSV file", "HTTPS feed"])
        self.address = field("https://…", limit=2048)
        self.file = button("Choose CSV…", self.choose)
        self.source = label("", "muted", True)
        self.points = []
        self.err = label("", "error", True)
        for w in (self.name, self.unit, self.kind, self.file, self.address, self.source, self.err):
            self.layout_box.addWidget(w)
        self.kind.currentIndexChanged.connect(self.mode)
        self.mode()
        self.finish("Add")

    def mode(self):
        i = self.kind.currentIndex()
        self.address.setVisible(i == 2)
        self.file.setVisible(i == 1)
        self.source.setVisible(i > 0)
        self.source.setText(
            (
                "",
                "date,value  ·  YYYY-MM-DD,42.5",
                "Public CSV only. Orbit stores the address and checks it while History is open.",
            )[i]
        )
        self.err.clear()

    def choose(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open CSV", "", "CSV (*.csv)")
        if path:
            try:
                from pathlib import Path

                self.points = read_csv(read_text(path).encode())
                self.source.setText(f"{len(self.points):,} observations")
                if not self.name.text().strip():
                    self.name.setText(Path(path).stem)
                self.err.clear()
            except (OSError, ValueError) as err:
                self.points = []
                self.err.setText(str(err))

    def accept(self):
        i = self.kind.currentIndex()
        self.url = self.address.text().strip() if i == 2 else ""
        u = QUrl(self.url)
        if not self.name.text().strip():
            self.err.setText("Enter a series name.")
        elif i == 1 and not self.points:
            self.err.setText("Choose a CSV file.")
        elif i == 2 and (not u.isValid() or u.scheme() != "https" or not u.host() or u.userInfo()):
            self.err.setText("Use a public HTTPS address without credentials.")
        else:
            if i != 1:
                self.points = []
            super().accept()


class History(Page):
    def __init__(self, host):
        super().__init__(host, 18, 10)
        self.series = choice("Active series")
        self.series.currentIndexChanged.connect(self.pick)
        self.more = IconButton("more", "Export or remove", self.options)
        self.add = IconButton("add", "Add history", self.create)
        self.layout_box.addLayout(row((self.series, 1), self.add, self.more))
        self.start = QWidget()
        first = box(self.start, (0, 18, 0, 0), 12)
        first.addWidget(label("New history", "heading"))
        first.addWidget(line())
        first.addWidget(button("Record a value", lambda: self.create(0), "action", 46))
        first.addWidget(button("Import CSV…", lambda: self.create(1), height=46))
        first.addWidget(button("Connect HTTPS feed…", lambda: self.create(2), height=46))
        first.addStretch()
        self.layout_box.addWidget(self.start)
        self.content = QWidget()
        b = box(self.content, 0, 9)
        self.layout_box.addWidget(self.content, 1)
        self.title = label("", "result", True)
        self.description = label("", "muted", True)
        self.chart = Chart(host)
        self.chart.scrubbed.connect(self.scrub)
        b.addWidget(self.title)
        b.addWidget(self.description)
        b.addWidget(self.chart, 1)
        ranges = row(spacing=6)
        for text, months in [("1M", 1), ("1Y", 12), ("5Y", 60), ("10Y", 120), ("All", 0)]:
            ranges.addWidget(button(text, lambda checked=False, n=months: self.range(n), "soft", 34), 1)
        b.addLayout(ranges)
        self.first = DayEdit("From")
        self.last = DayEdit("To")
        self.first.dateChanged.connect(self.render)
        self.last.dateChanged.connect(self.render)
        b.addLayout(row((label("FROM", "caption"), 1), (label("TO", "caption"), 1)))
        b.addLayout(row((self.first, 1), (self.last, 1)))
        self.values = label("", "muted", True)
        b.addWidget(self.values)
        self.notice = label("", "muted", True)
        b.addWidget(self.notice)
        b.addWidget(line())
        self.observe_btn = button("Record", self.observe, "soft")
        self.clip = button("Save note", self.record, "soft")
        self.refresh_btn = IconButton("refresh", "Refresh feed", self.fetch)
        self.calendar = IconButton("calendar", "See dates on dial", self.on_dial)
        b.addLayout(row((self.observe_btn, 1), self.refresh_btn, self.calendar, (self.clip, 1)))
        self.layout_box.addStretch(0)
        self.rows = []
        self.trace = Trace([])
        self.reply = None
        self.manager = QNetworkAccessManager(self)
        self.timer = QTimer(self)
        self.timer.setInterval(300000)
        self.timer.timeout.connect(self.fetch)
        self.reload(self.store.get("selected_series"))

    def current(self):
        i = self.series.currentIndex()
        return self.rows[i] if 0 <= i < len(self.rows) else None

    def reload(self, sid=None):
        self.rows = self.store.series()
        with QSignalBlocker(self.series):
            self.series.clear()
            for r in self.rows:
                self.series.addItem(r["name"], r["id"])
            self.series.setCurrentIndex(max(0, self.series.findData(sid)))
        for w in (self.series, self.more, self.add, self.content):
            w.setVisible(bool(self.rows))
        self.start.setVisible(not self.rows)
        self.pick()

    def pick(self):
        self.stop()
        entry = self.current()
        if not entry:
            self.trace = Trace([])
            return
        self.store.set("selected_series", entry["id"])
        self.observe_btn.setVisible(not entry["url"])
        self.refresh_btn.setVisible(bool(entry["url"]))
        self.trace = self.store.trace(entry["id"])
        self.chart.bind(self.trace)
        self.notice.clear()
        self.range(12)
        if self.isVisible():
            self.shown()

    def create(self, source=0):
        d = AddSeries(self)
        d.kind.setCurrentIndex(int(source))
        if d.exec() != QDialog.Accepted:
            return
        sid = self.store.create_series(d.name.text(), d.unit.text(), d.url, d.points)
        self.reload(sid)
        if not d.points and not d.url:
            self.observe()

    def options(self):
        linked = self.store.get("wheel_series") == self.current()["id"]
        menu(
            self.more,
            [
                ("Remove from calendar" if linked else "Show on calendar", self.toggle_link),
                ("Export CSV…", self.export),
                None,
                ("Remove series…", self.remove),
            ],
        )

    def toggle_link(self):
        sid = self.current()["id"]
        self.store.set("wheel_series", None if self.store.get("wheel_series") == sid else sid)
        self.host.show_tool(0)

    def export(self):
        save_dialog(self, "Orbit-history.csv", csv_text(self.trace.points))

    def remove(self):
        if confirm(self, "Remove this series and all of its values?"):
            self.store.remove_series(self.current()["id"])
            self.reload()

    def set_span(self, left, right):
        with QSignalBlocker(self.first), QSignalBlocker(self.last):
            self.first.setDate(QDate(left))
            self.last.setDate(QDate(right))
        self.render()

    def range(self, months):
        if self.trace.points:
            start, end = self.trace.dates[0], self.trace.dates[-1]
            self.set_span(max(start, shift_months(end, -months)) if months else start, end)
        else:
            self.set_span(self.host.cursor.day, self.host.cursor.day)

    def select_day(self, day):
        self.set_span(day, self.trace.dates[-1] if self.trace.dates else day)

    def scrub(self, day):
        self.first.setDate(QDate(day))

    def render(self):
        entry = self.current()
        if not entry:
            return
        a, b = self.first.date().toPython(), self.last.date().toPython()
        self.chart.left = a
        self.chart.right = b
        self.chart.update()
        self.comparison = self.trace.compare(a, b)
        self.clip.setEnabled(self.comparison is not None)
        measure = entry["unit"]
        e = self.trace.at(b)
        self.title.setText((display(e[1], 12) + " " + measure).strip() if e else "—")
        if not self.comparison:
            self.values.setText(
                "No reading on or before the selected date." if self.trace.points else ""
            )
            self.description.setText("")
            return
        diff = self.comparison
        sign = "+" if diff.delta > 0 else ""
        change = f"{sign}{display(diff.delta, 10)} {measure}".strip()
        if diff.percent is not None:
            change += f"   ({display(diff.percent, 6)}%)"
        self.description.setText(change)
        self.values.setText(
            f"{diff.start:%d %b %Y}   {display(diff.before, 12)} {measure}\n{diff.end:%d %b %Y}   {display(diff.after, 12)} {measure}"
        )

    def observe(self):
        self.capture("", chosen=self.current()["id"])

    def capture(self, value, unit="", name="", chosen=None):
        """Keep a calculation as a dated reading. Never overwrite a linked feed."""
        dlg = Dialog(self.host, "Record value")
        target = choice("Destination")
        target.addItem("New history", None)
        for series in self.store.series():
            if not series["url"]:
                text = series["name"]
                if series["unit"]:
                    text += f" · {series['unit']}"
                target.addItem(text, series["id"])
        if chosen is not None:
            target.setCurrentIndex(max(0, target.findData(chosen)))
        title = field("History name", name, 64)
        units = field("Unit (optional)", unit, 24)
        day = DayEdit("Record date", self.host.cursor.day)
        amount = field("Value", value, 80)
        message = label("", "muted", True)
        for w in (target, title, units, day, amount, message):
            dlg.layout_box.addWidget(w)

        def changed():
            new = target.currentData() is None
            title.setVisible(new)
            units.setVisible(new)
            message.clear()

        target.currentIndexChanged.connect(changed)
        changed()
        dlg.finish()
        if chosen is not None:
            amount.setFocus()
        else:
            title.setFocus()
        while dlg.exec() == QDialog.Accepted:
            try:
                val = number(amount.text())
                when = day.date().toPython()
                sid = target.currentData()
                if sid is None:
                    sid = self.store.create_series(title.text(), units.text(), points=[(when, val)])
                else:
                    previous = self.store.trace(sid).at(when)
                    if (
                        previous
                        and previous[0] == when
                        and not confirm(self, f"Replace {display(previous[1])} on {when}?")
                    ):
                        continue
                    self.store.observe(sid, when, val)
                self.host.cursor.select(when)
                self.reload(sid)
                self.select_day(when)
                self.host.show_tool(6)
                return
            except ValueError as e:
                message.setText(str(e))

    def record(self):
        d = self.comparison
        if not d:
            return
        unit = self.current()["unit"]
        content = f"@{d.start}  {display(d.before)} {unit}\n@{d.end}  {display(d.after)} {unit}\n{self.description.text()}"
        self.host.open_note(self.current()["name"] + "\n" + content)

    def on_dial(self):
        self.store.set("wheel_series", self.current()["id"])
        self.host.cursor.select(self.last.date().toPython())
        self.host.anchor = self.first.date().toPython()
        self.host.show_tool(0)

    def fetch(self):
        entry = self.current()
        if not entry or not entry["url"] or self.reply or not self.isVisible():
            return
        url = QUrl(entry["url"])
        if url.scheme() != "https" or not url.host() or url.userInfo():
            return
        req = QNetworkRequest(url)
        req.setTransferTimeout(15000)
        req.setAttribute(
            QNetworkRequest.RedirectPolicyAttribute, QNetworkRequest.SameOriginRedirectPolicy
        )
        req.setAttribute(QNetworkRequest.CookieLoadControlAttribute, QNetworkRequest.Manual)
        req.setAttribute(QNetworkRequest.CookieSaveControlAttribute, QNetworkRequest.Manual)
        self.reply = self.manager.get(req)
        reply = self.reply
        reply.setReadBufferSize(MAX_BYTES + 1)
        self.notice.setText("Refreshing…")

        def limit():
            if reply.bytesAvailable() > MAX_BYTES:
                reply.abort()

        reply.readyRead.connect(limit)

        def done():
            reply.deleteLater()
            if self.reply is not reply:
                return
            self.reply = None
            if reply.error() != QNetworkReply.NoError:
                self.notice.setText("Refresh failed. " + reply.errorString()[:100])
                return
            try:
                points = read_csv(bytes(reply.readAll()))
                follow = not self.trace.points or self.last.date().toPython() == self.trace.dates[-1]
                empty = not self.trace.points
                self.store.replace_series(entry["id"], points)
                self.trace = Trace(points)
                self.chart.bind(self.trace)
                if empty:
                    self.range(12)
                elif follow:
                    self.set_span(self.first.date().toPython(), self.trace.dates[-1])
                else:
                    self.render()
                self.notice.setText(datetime.now().strftime("Updated at %H:%M"))
            except ValueError as e:
                self.notice.setText(str(e))

        reply.finished.connect(done)

    def stop(self):
        self.timer.stop()
        if self.reply:
            previous, self.reply = self.reply, None
            previous.abort()

    def shown(self):
        if self.current() and self.current()["url"]:
            self.timer.start()
            self.fetch()
