"""Searchable, date-linked notebook. Editor contents never pass through a web renderer."""

from datetime import datetime

from PySide6.QtCore import QSignalBlocker, Qt, QTimer
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QStackedWidget,
    QWidget,
)

from ..dates import links
from ..files import note_texts, pretty
from .common import Page, box, button, confirm, field, label, line, load_dialog, menu, row, save_dialog
from .icons import IconButton
from .theme import font


def title_of(text):
    return next(
        (s.strip()[:90] for s in text.splitlines() if s.strip() and not s.startswith("@")), "Untitled"
    )


class Notes(Page):
    def __init__(self, host):
        super().__init__(host, (16, 12, 16, 12))
        self.nid = None
        self.trashed = False
        self.dirty = False
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(300)
        self.timer.timeout.connect(self.flush)
        self.pages = QStackedWidget()
        self.layout_box.addWidget(self.pages)
        self.make_list()
        self.make_editor()

    def make_list(self):
        page = QWidget()
        self.pages.addWidget(page)
        b = box(page)
        self.search = field("Search notes")
        self.search.setClearButtonEnabled(True)
        self.more = IconButton("more", "Import, export and deleted notes", self.library_menu)
        self.add = IconButton("edit", "New note · Alt+N", lambda: self.new())
        b.addLayout(row((self.search, 1), self.add, self.more))
        self.info = label("", "muted")
        b.addWidget(self.info)
        self.entries = QListWidget()
        self.entries.setWordWrap(False)
        self.entries.setTextElideMode(Qt.ElideRight)
        self.entries.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.entries.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.entries.setAccessibleName("Notes")
        self.entries.setMinimumHeight(120)
        self.entries.setSpacing(2)
        self.entries.itemClicked.connect(self.select)
        self.entries.itemActivated.connect(self.select)
        self.search.textChanged.connect(self.relist)
        self.search.returnPressed.connect(self.first)
        b.addWidget(self.entries, 1)
        self.empty = button("New note", lambda: self.new(), "action")
        b.addWidget(self.empty)
        b.addStretch(0)

    def make_editor(self):
        page = QWidget()
        self.pages.addWidget(page)
        b = box(page)
        self.back = button("‹  Notes", lambda: self.library(), "flat", 36)
        self.status = label("", "muted")
        self.pin = IconButton("pin", "Pin note")
        self.pin.setCheckable(True)
        self.pin.clicked.connect(self.pin_note)
        self.options = IconButton("more", "Note actions", self.editor_menu)
        b.addLayout(row(self.back, None, self.status, self.pin, self.options))
        b.addWidget(line())
        self.title = field("Title", limit=240)
        self.title.setFont(font(22, 600))
        self.title.setObjectName("noteTitle")
        self.title.returnPressed.connect(lambda: self.editor.setFocus())
        self.editor = QPlainTextEdit()
        self.editor.setAccessibleName("Note body")
        self.editor.setPlaceholderText("Write a note…")
        self.editor.setFont(font(16, 400))
        self.editor.setObjectName("paper")
        self.editor.setMinimumHeight(110)
        self.editor.setTabChangesFocus(True)
        self.title.textChanged.connect(self.changed)
        self.editor.textChanged.connect(self.changed)
        b.addWidget(self.title)
        b.addWidget(self.editor, 1)
        b.addWidget(line())
        self.date_link = button("", self.jump, "flat", 36)
        self.insert = IconButton("calendar", "Link the selected calendar date", self.insert_tag)
        self.counter = label("", "muted")
        b.addLayout(row(self.date_link, None, self.counter, self.insert))
        self.restore = button("Restore note", self.restore_note, "action")
        b.addWidget(self.restore)

    def text(self):
        return self.title.text() + "\n" + self.editor.toPlainText()

    def library_menu(self):
        menu(
            self.more,
            [
                ("All notes" if self.trashed else "Recently deleted", self.toggle_trash),
                None,
                ("Import notes…", self.read),
                ("Export all notes…", self.backup),
            ],
        )

    def editor_menu(self):
        actions = [("Export as text…", self.export)]
        if self.trashed:
            actions.append(("Delete permanently…", self.erase))
        else:
            actions.extend(
                [
                    ("Duplicate", self.duplicate),
                    ("Export all notes…", self.backup),
                    None,
                    ("Move to deleted", self.trash),
                ]
            )
        menu(self.options, actions)

    def toggle_trash(self):
        self.trashed = not self.trashed
        self.library("")

    def library(self, query=None):
        self.flush()
        self.pages.setCurrentIndex(0)
        if query is not None:
            self.search.setText(query)
        self.relist()
        self.search.setFocus()

    def relist(self):
        items = self.store.notes(self.search.text(), self.trashed)
        self.entries.clear()
        for entry in items:
            text = entry["body"]
            title = title_of(text)
            stamp = datetime.fromtimestamp(entry["edited"] / 1e9).strftime("%d %b %Y")
            description = next((s.strip() for s in text.splitlines()[1:] if s.strip()), "")
            item = QListWidgetItem(
                ("●  " if entry["pinned"] else "") + title + "\n" + stamp + "    " + description[:65]
            )
            item.setData(Qt.UserRole, entry["id"])
            self.entries.addItem(item)
        self.add.setVisible(not self.trashed)
        self.empty.setVisible(not self.trashed and not items)
        self.entries.setVisible(bool(items))
        self.info.setText(
            ("Deleted · " if self.trashed else "")
            + str(len(items))
            + (" note" if len(items) == 1 else " notes")
        )
        if not items and not self.trashed:
            self.pages.widget(0).layout().setAlignment(self.empty, Qt.AlignTop)

    def first(self):
        if self.entries.count():
            self.select(self.entries.item(0))

    def select(self, item):
        if self.pages.currentIndex() == 0:
            self.open_note(item.data(Qt.UserRole))

    def open_note(self, nid=None, text=""):
        self.flush()
        self.nid = nid
        entry = self.store.note(nid) if nid is not None else None
        if entry:
            text = entry["body"]
        trashed = bool(entry and entry["deleted"])
        self.trashed = trashed
        # Preserve long first lines verbatim when a text file has no title.
        title, _, rest = text.partition("\n")
        if len(title) > 240:
            title, rest = "", text
        with QSignalBlocker(self.title), QSignalBlocker(self.editor):
            self.title.setText(title)
            self.editor.setPlainText(rest)
        self.title.setReadOnly(trashed)
        self.editor.setReadOnly(trashed)
        self.restore.setVisible(trashed)
        self.insert.setVisible(not trashed)
        self.pin.setVisible(not trashed)
        self.pin.setChecked(bool(entry and entry["pinned"]))
        self.status.setText("Deleted" if trashed else "")
        self.dirty = False
        self.pages.setCurrentIndex(1)
        self.metrics()
        if nid is None and text.strip():
            self.dirty = True
            self.flush()
        (self.title if not title and not trashed else self.editor).setFocus()

    def metrics(self):
        words = self.text().split()
        self.counter.setText(str(len(words)) + (" word" if len(words) == 1 else " words"))
        self.dates = sorted(links(self.text()))
        self.date_link.setVisible(bool(self.dates))
        if self.dates:
            self.date_link.setText(
                self.dates[0].strftime("%d %b %Y")
                if len(self.dates) == 1
                else f"{len(self.dates)} dates"
            )

    def changed(self):
        self.dirty = True
        self.status.setText("…")
        self.metrics()
        self.timer.start()

    def flush(self):
        self.timer.stop()
        if not self.dirty:
            return
        if self.nid is not None or self.text().strip():
            self.nid = self.store.save_note(self.nid, self.text())
            self.status.setText("Saved")
        else:
            self.status.clear()
        self.dirty = False

    def new(self, text=""):
        if not text and self.search.text().startswith("@") and links(self.search.text()):
            text = "\n" + self.search.text() + "\n"
        self.open_note(None, text)

    def for_day(self, day):
        self.trashed = False
        query = "@" + day.isoformat()
        self.library(query)
        if self.entries.count() == 0:
            self.new()
        elif self.entries.count() == 1:
            self.first()

    def insert_tag(self):
        d = self.host.cursor.day
        if d not in self.dates:
            self.editor.appendPlainText("@" + d.isoformat())
        self.editor.moveCursor(QTextCursor.End)
        self.editor.setFocus()

    def jump(self):
        def go(day):
            self.host.cursor.select(day)
            self.host.show_tool(0)

        if len(self.dates) == 1:
            go(self.dates[0])
        elif self.dates:
            menu(
                self.date_link,
                [
                    (d.strftime("%a, %d %b %Y"), lambda checked=False, day=d: go(day))
                    for d in self.dates
                ],
            )

    def pin_note(self, enabled):
        self.flush()
        if self.nid is None:
            self.nid = self.store.save_note(None, self.text())
        self.store.flag(self.nid, "pinned", enabled)

    def duplicate(self):
        self.open_note(None, self.text())

    def trash(self):
        self.flush()
        if self.nid is not None:
            self.store.flag(self.nid, "deleted", True)
        self.library()

    def restore_note(self):
        self.store.flag(self.nid, "deleted", False)
        self.open_note(self.nid)

    def erase(self):
        if confirm(self, "Permanently delete this note?"):
            self.store.erase(self.nid)
            self.library()

    def read(self):
        def consumer(text, path):
            bodies = [text] if path.suffix.lower() == ".txt" else note_texts(text)
            self.store.merge_notes(bodies)
            self.trashed = False
            self.library("")

        load_dialog(self, "Notes (*.json *.txt)", consumer, 50_000_000)

    def backup(self):
        self.flush()
        save_dialog(self, "Orbit-notes.json", pretty(notes=[r["body"] for r in self.store.notes()]))

    def export(self):
        self.flush()
        save_dialog(self, "Orbit-note.txt", self.text())

    def shown(self):
        if self.pages.currentIndex() == 0:
            self.relist()
            if not self.store.notes() and not self.store.notes(deleted=True):
                self.open_note()
