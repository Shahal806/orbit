"""A single compact desktop window, with one visible tool at a time."""

from datetime import date

from PySide6.QtCore import QPoint, QSize, Qt
from PySide6.QtGui import QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QFrame,
    QSizePolicy,
    QStackedWidget,
    QWidget,
)

from ..dates import Cursor, parse_day
from ..files import ACCENT
from .calendar_view import CalendarPage
from .common import Scroll, box, button, label, menu, row, show_error
from .history import History
from .icons import IconButton, emblem, icon
from .notes import Notes
from .numbers import Calculator, Clock, Formulas, Units
from .palette import PaletteDialog
from .theme import Theme

TOOLS = ("Calendar", "Calculator", "Scientific", "Units", "Time", "Formulas", "History", "Notes")
CONTROLS = Qt.WindowMinMaxButtonsHint | Qt.WindowCloseButtonHint | Qt.WindowSystemMenuHint


class Switcher(QFrame):
    def __init__(self, host):
        super().__init__(host, Qt.Popup | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint)
        self.host = host
        self.setObjectName("toolMenu")
        self.items = []
        self.setFixedWidth(264)
        self.layout_box = box(self, 7, 2)
        for i, name in enumerate(TOOLS):
            item = button("", lambda checked=False, i=i: self.choose(i), "item", 32)
            item.setAccessibleName(name)
            item.setFocusPolicy(Qt.StrongFocus)
            item.installEventFilter(self)
            glyph = label()
            caption = label(name)
            shortcut = label(f"Alt {i + 1}", "muted")
            r = box(item, (13, 0, 12, 0), 12, True)
            r.addWidget(glyph)
            r.addWidget(caption, 1)
            r.addWidget(shortcut)
            for child in (glyph, caption, shortcut):
                child.setAttribute(Qt.WA_TransparentForMouseEvents)
            self.layout_box.addWidget(item)
            self.items.append((item, glyph))

    def open(self):
        trigger = self.host.trigger
        origin = trigger.mapToGlobal(QPoint(0, trigger.height() + 6))
        available = self.host.screen().availableGeometry()
        h = max(34, min(46, (self.host.height() - 90) // 8))
        for i, (b, img) in enumerate(self.items):
            img.setPixmap(icon(TOOLS[i].lower(), self.host.theme.ink).pixmap(20, 20))
            b.setFixedHeight(h)
            b.setProperty("current", i == self.host.active)
            b.style().unpolish(b)
            b.style().polish(b)
        self.setFixedHeight(h * 8 + 30)
        self.move(
            min(origin.x(), available.right() - self.width()),
            max(available.top(), min(origin.y(), available.bottom() - self.height())),
        )
        self.show()
        self.items[self.host.active][0].setFocus()

    def choose(self, i):
        self.close()
        self.host.show_tool(i)

    def eventFilter(self, w, e):
        from PySide6.QtCore import QEvent

        if e.type() == QEvent.KeyPress:
            if e.key() in (Qt.Key_Up, Qt.Key_Down):
                i = [b for b, _ in self.items].index(w)
                self.items[(i + (1 if e.key() == Qt.Key_Down else -1)) % len(self.items)][0].setFocus()
                return True
            if e.key() in (Qt.Key_Return, Qt.Key_Enter):
                w.click()
                return True
            if e.key() == Qt.Key_Escape:
                self.close()
                return True
        return super().eventFilter(w, e)


class Window(QWidget):
    def __init__(self, store, initial_day=None):
        super().__init__()
        self.store = store
        self.theme = Theme(store.get("accent", ACCENT), store.get("dark", False))
        self.cursor = Cursor(initial_day or date.today())
        self.anchor = parse_day(store.get("anchor", str(date.today())))
        self.active = -1
        self.setWindowFlags(Qt.Window | Qt.WindowTitleHint | CONTROLS)
        self.setWindowTitle("Orbit")
        self.setObjectName("window")
        self.setMinimumSize(340, 420)
        area = QApplication.primaryScreen().availableGeometry()
        width, height = store.get("window_size", [448, 760])
        self.resize(min(width, area.width()), min(height, area.height() - 56))
        layout = box(self, 0, 0)
        self.header = QWidget()
        self.header.setObjectName("header")
        self.header.setFixedHeight(60)
        head = box(self.header, (12, 0, 10, 0), 4, True)
        self.trigger = button("", self.open_menu, "switch", 40)
        self.trigger.setIconSize(QSize(30, 30))
        self.trigger.setToolTip("Switch tool · Ctrl+K")
        self.color = IconButton("swatch", "Palette", self.palette_dialog, 34)
        self.night = IconButton("moon", "Toggle light and dark", self.toggle_dark, 34)
        self.pin = IconButton("pin", "Pin on top", side=34)
        self.pin.setCheckable(True)
        self.pin.toggled.connect(self.set_pin)
        self.more = IconButton("more", "More actions", self.options, 30)
        head.addWidget(self.trigger)
        head.addStretch()
        for b in (self.color, self.night, self.pin, self.more):
            head.addWidget(b)
        layout.addWidget(self.header)
        self.stack = QStackedWidget()
        self.stack.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        layout.addWidget(self.stack, 1)
        self.switcher = Switcher(self)
        self.calendar = CalendarPage(self)
        self.calculator = Calculator(self)
        self.notes = Notes(self)
        self.history = History(self)
        self.formulas = Formulas(self)
        self.units = Units(self)
        self.clock = Clock(self)
        self.pages = [
            self.calendar,
            self.calculator,
            self.calculator,
            self.units,
            self.clock,
            self.formulas,
            self.history,
            self.notes,
        ]
        self.views = {}
        for i, page in enumerate(self.pages):
            if page not in self.views:
                view = Scroll(page)
                self.stack.addWidget(view)
                self.views[page] = view
            self.shortcut("Alt+" + str(i + 1), lambda i=i: self.show_tool(i))
        self.shortcut("Ctrl+K", self.open_menu)
        self.shortcut("Alt+N", self.quick)
        self.shortcut("Ctrl+Shift+P", self.pin.click)
        self.shortcut("Ctrl+Shift+D", self.toggle_dark)
        self.shortcut("Ctrl+S", self.save_active)
        self.shortcut("Ctrl+Q", self.close)
        self.shortcut("Ctrl+T", self.today)
        self.shortcut("Ctrl+F", self.find_notes)
        self.refresh_theme()
        self.show_tool(0)
        if store.get("pinned", False):
            self.pin.setChecked(True)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "calendar"):
            self.calendar.adapt()

    def shortcut(self, key, fn):
        command = QShortcut(QKeySequence(key), self)
        command.activated.connect(fn)

    def show_tool(self, i):
        if self.active == 7:
            self.notes.flush()
        if self.active == 6:
            self.history.stop()
        if self.active == 0:
            self.store.set("anchor", str(self.anchor))
        self.active = i
        self.trigger.setText(" " + TOOLS[i] + "  ▾")
        self.trigger.setAccessibleName("Switch tool, " + TOOLS[i])
        page = self.pages[i]
        view = self.views[page]
        self.stack.setCurrentWidget(view)
        if i in (1, 2):
            self.calculator.mode(i == 2)
        page.shown()
        view.verticalScrollBar().setValue(0)

    def save_active(self):
        if self.active == 7:
            self.notes.flush()
        if self.active == 5:
            self.formulas.save()
        if self.active in (1, 2):
            self.calculator.clip()

    def today(self):
        self.show_tool(0)
        self.calendar.jump_today()

    def find_notes(self):
        self.show_tool(7)
        self.notes.library()
        self.notes.search.selectAll()

    def quick(self):
        self.show_tool(7)
        self.notes.open_note()

    def open_note(self, text):
        self.show_tool(7)
        self.notes.open_note(None, text)

    def record(self, title, body):
        self.open_note(f"{title}\n@{self.cursor.day}\n{body}")

    def open_day_notes(self, day):
        self.show_tool(7)
        self.notes.for_day(day)

    def open_menu(self):
        self.switcher.open()

    def refresh_theme(self):
        t = self.theme
        self.night.key = "sun" if t.dark else "moon"
        t.apply()
        self.trigger.setIcon(QIcon(emblem(t.edge, t.ink)))
        self.setWindowIcon(QIcon(emblem(t.dial, "#fafaf2", 256, True)))
        for page in self.views:
            page.theme_changed()

    def set_pin(self, checked):
        self.store.set("pinned", checked)
        visible = self.isVisible()
        self.setWindowFlag(Qt.WindowStaysOnTopHint, checked)
        if visible:
            self.show()

    def palette_dialog(self):
        picker = PaletteDialog(self)
        if picker.exec() == QDialog.Accepted:
            color = picker.value()
            self.theme = Theme(color, self.theme.dark)
            self.store.set("accent", color)
            self.refresh_theme()

    def toggle_dark(self):
        self.theme = Theme(self.theme.accent, not self.theme.dark)
        self.store.set("dark", self.theme.dark)
        self.refresh_theme()

    def options(self):
        menu(
            self.more,
            [
                ("New note     Alt+N", self.quick),
                ("Today     Ctrl+T", self.today),
                None,
                ("Back up workspace…", self.backup),
                ("Keyboard shortcuts", self.keys),
                None,
                ("Quit Orbit", self.close),
            ],
        )

    def keys(self):
        d = QDialog(self)
        d.setWindowTitle("Orbit · Shortcuts")
        layout = box(d, 18, 12)
        for action, key in [
            ("Tools", "Ctrl+K"),
            ("Choose tool", "Alt+1 … 8"),
            ("New note", "Alt+N"),
            ("Find notes", "Ctrl+F"),
            ("Save", "Ctrl+S"),
            ("Today", "Ctrl+T"),
            ("Pin window", "Ctrl+Shift+P"),
            ("Light / dark", "Ctrl+Shift+D"),
            ("Turn dial", "←  →"),
            ("Jump ten years", "PgUp / PgDn"),
        ]:
            layout.addLayout(row(label(action), None, label(key, "muted"), spacing=20))
        d.exec()

    def backup(self):
        filename = f"Orbit-{date.today()}.sqlite3"
        path, _ = QFileDialog.getSaveFileName(
            self, "New workspace backup", filename, "SQLite (*.sqlite3)"
        )
        if path:
            self.notes.flush()
            self.store.set("anchor", str(self.anchor))
            try:
                self.store.backup(path)
            except (OSError, ValueError) as e:
                show_error(self, e)

    def closeEvent(self, e):
        if not self.formulas.discard():
            e.ignore()
            return
        self.history.stop()
        self.notes.flush()
        self.store.set("anchor", str(self.anchor))
        if not self.isMaximized() and not self.isFullScreen() and not self.isMinimized():
            self.store.set("window_size", [self.width(), self.height()])
        e.accept()
