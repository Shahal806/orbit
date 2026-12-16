from datetime import date
from pathlib import Path

from PySide6.QtCore import QDate, QPoint, Qt, QTimer
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QApplication,
    QComboBox,
    QDateEdit,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..dates import FIRST, LAST
from ..files import read_text, write_text


def box(parent=None, margins=0, spacing=10, horizontal=False):
    layout = (QHBoxLayout if horizontal else QVBoxLayout)(parent)
    layout.setContentsMargins(*((margins,) * 4 if isinstance(margins, int) else margins))
    layout.setSpacing(spacing)
    return layout


def row(*items, spacing=8):
    layout = box(horizontal=True, spacing=spacing)
    for item in items:
        if item is None:
            layout.addStretch()
        elif isinstance(item, tuple):
            layout.addWidget(*item)
        elif isinstance(item, (QHBoxLayout, QVBoxLayout)):
            layout.addLayout(item)
        else:
            layout.addWidget(item)
    return layout


def line():
    sep = QFrame()
    sep.setObjectName("separator")
    sep.setFixedHeight(1)
    return sep


def label(text="", style="", wrap=False):
    widget = QLabel(text)
    widget.setObjectName(style)
    widget.setTextFormat(Qt.PlainText)
    widget.setWordWrap(wrap)
    if wrap:
        widget.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
    return widget


def button(text, slot=None, role="", height=40):
    widget = QPushButton(text)
    widget.setMinimumHeight(height)
    widget.setObjectName(role)
    widget.setCursor(Qt.PointingHandCursor)
    widget.setAutoDefault(False)
    if slot:
        widget.clicked.connect(slot)
    return widget


def field(hint, value="", limit=512):
    widget = QLineEdit()
    widget.setAccessibleName(hint)
    widget.setPlaceholderText(hint)
    widget.setMinimumHeight(40)
    widget.setMaxLength(limit)
    widget.setText(value)
    widget.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
    return widget


class Choice(QComboBox):
    def paintEvent(self, event):
        from PySide6.QtGui import QPainter, QPen

        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(self.palette().text().color(), 1.6, Qt.SolidLine, Qt.RoundCap))
        x = self.width() - 17
        y = self.height() // 2
        p.drawLine(x - 4, y - 2, x, y + 2)
        p.drawLine(x, y + 2, x + 4, y - 2)
        p.end()


def choice(name, items=()):
    widget = Choice()
    widget.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
    widget.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
    widget.setAccessibleName(name)
    widget.setMinimumHeight(40)
    widget.addItems(list(items))
    return widget


class DayEdit(QDateEdit):
    def __init__(self, name, day=None):
        super().__init__()
        self.setAccessibleName(name)
        self.setDateRange(QDate(FIRST), QDate(LAST))
        self.setDisplayFormat("dd MMM yyyy")
        self.setButtonSymbols(QAbstractSpinBox.NoButtons)
        self.setKeyboardTracking(False)
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumHeight(38)
        self.setDate(QDate(day or date.today()))
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.setMinimumWidth(120)


def menu(button, actions):
    m = QMenu(button)
    m.setAttribute(Qt.WA_DeleteOnClose)
    for action in actions:
        if not action:
            m.addSeparator()
            continue
        title, fn = action
        m.addAction(title, fn)
    m.popup(button.mapToGlobal(QPoint(0, button.height())))
    return m


def confirm(parent, question):
    return (
        QMessageBox.question(
            parent, "Orbit", question, QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        == QMessageBox.Yes
    )


def show_error(parent, message):
    box = QMessageBox(QMessageBox.Warning, "Orbit", "", QMessageBox.Ok, parent)
    box.setTextFormat(Qt.PlainText)
    box.setText(str(message)[:280])
    box.exec()


def save_dialog(parent, filename, contents):
    suffix = Path(filename).suffix
    path, _ = QFileDialog.getSaveFileName(
        parent, "Export", filename, f"{suffix[1:].upper()} (*{suffix})"
    )
    if not path:
        return
    try:
        write_text(path, contents)
    except OSError as e:
        show_error(parent, e)


def load_dialog(parent, kind, consumer, limit=5_000_000):
    path, _ = QFileDialog.getOpenFileName(parent, "Import", "", kind)
    if not path:
        return
    try:
        consumer(read_text(path, limit), Path(path))
    except (ValueError, OSError) as e:
        show_error(parent, e)


def copy_button(value):
    from .icons import IconButton

    widget = IconButton("copy", "Copy result")

    def copy():
        text = value()
        if not text:
            return
        QApplication.clipboard().setText(text)
        widget.key = "check"
        widget.recolor()
        QTimer.singleShot(850, widget, reset)

    def reset():
        widget.key = "copy"
        widget.recolor()

    widget.clicked.connect(copy)
    return widget


class Page(QWidget):
    def __init__(self, host, margins=18, spacing=12):
        super().__init__()
        self.host = host
        self.store = host.store
        self.setObjectName("page")
        self.layout_box = box(self, margins, spacing)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)

    def shown(self):
        pass

    def theme_changed(self):
        self.update()


class Scroll(QScrollArea):
    def __init__(self, page):
        super().__init__()
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setWidget(page)
        self.viewport().setObjectName("blank")
        self.setFocusPolicy(Qt.NoFocus)


class Dialog(QDialog):
    def __init__(self, host, title):
        super().__init__(host)
        self.host = host
        self.setWindowTitle(title)
        self.layout_box = box(self, 16, 12)
        self.setMinimumWidth(302)
        self.resize(330, 140)

    def finish(self, title="Save"):
        ok = button(title, self.accept, "action")
        ok.setDefault(True)
        self.layout_box.addLayout(row(None, button("Cancel", self.reject, "flat"), ok))
