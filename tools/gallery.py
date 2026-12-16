"""Render real native widgets from a disposable, deterministic example workspace."""

from datetime import date
from os import environ
from pathlib import Path

environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QColor, QPainter, QPixmap
from PySide6.QtWidgets import QApplication

from orbit.files import document, note_texts
from orbit.series import read_csv
from orbit.store import Store
from orbit.ui.theme import configure_fonts
from orbit.ui.window import Window

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "shots"
EXAMPLES = ROOT / "examples"


def run():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    app = QApplication([])
    app.setStyle("Fusion")
    configure_fonts()
    store = Store(":memory:")
    store.merge_notes(note_texts((EXAMPLES / "garden.json").read_text(encoding="utf-8")))
    sid = store.create_series(
        "Pear tree", "cm", points=read_csv((EXAMPLES / "pear-tree.csv").read_bytes())
    )
    store.set("wheel_series", sid)
    store.set("anchor", "2016-07-27")
    key = store.save_formula(None, document((EXAMPLES / "growth.json").read_text(encoding="utf-8")))
    w = Window(store, date(2026, 7, 27))
    w.show()
    w.resize(428, 760)
    # A fixed reference keeps today's highlight out of the sample on most machines.
    w.calendar.today.setFocusPolicy(Qt.TabFocus)

    def grab(name):
        for _ in range(3):
            app.processEvents()
        if w.focusWidget():
            w.focusWidget().clearFocus()
        app.processEvents()
        assert not w.views[w.pages[w.active]].horizontalScrollBar().maximum()
        p = w.grab()
        p.save(str(OUTPUT / (name + ".png")))
        return p

    wheel = grab("calendar")
    w.resize(360, 535)
    grab("compact")
    w.resize(428, 760)
    w.show_tool(1)
    w.calculator.expr.setText("(294 − 42) ÷ 10")
    w.calculator.solve()
    grab("calculator")
    w.show_tool(6)
    w.history.range(120)
    w.toggle_dark()
    chart = grab("history")
    w.show_tool(7)
    w.notes.first()
    w.toggle_dark()
    book = grab("notes")
    w.show_tool(5)
    w.formulas.load(key)
    grab("formula")
    w.show_tool(4)
    w.toggle_dark()
    grab("time")
    w.show_tool(2)
    w.resize(340, 420)
    w.calculator.expr.setText("sqrt(144) × cos(60)")
    w.calculator.solve()
    grab("scientific")
    w.close()
    store.close()
    images = [wheel, chart, book]
    gap = 14
    width = sum(p.width() for p in images) + gap * 4
    sheet = QPixmap(width, images[0].height() + gap * 2)
    sheet.fill(QColor("#c6c6bb"))
    painter = QPainter(sheet)
    for i, img in enumerate(images):
        painter.drawPixmap(QPoint(gap + i * (gap + img.width()), gap), img)
    painter.end()
    sheet.save(str(OUTPUT / "orbit.png"))


if __name__ == "__main__":
    run()
