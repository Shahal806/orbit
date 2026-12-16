from datetime import date
from decimal import Decimal

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest

from orbit.__main__ import dispatch
from orbit.ui.palette import PaletteDialog
from orbit.ui.theme import Theme, contrast
from orbit.ui.window import CONTROLS

from .window_test_base import WindowTest


class Native(WindowTest):
    def test_pin_and_theme(self):
        w = self.window
        self.assertEqual(w.windowFlags() & CONTROLS, CONTROLS)
        self.click(w.pin)
        self.assertTrue(w.windowFlags() & Qt.WindowStaysOnTopHint)
        self.click(w.night)
        self.assertTrue(w.theme.dark)
        self.assertTrue(self.store.get("dark"))
        self.click(w.pin)
        self.assertFalse(w.windowFlags() & Qt.WindowStaysOnTopHint)
        dispatch(w, "toggle")
        self.assertFalse(w.isVisible())
        dispatch(w, "toggle")
        self.assertTrue(w.isVisible())
        dispatch(w, "2000-02-29")
        self.assertEqual(w.cursor.day, date(2000, 2, 29))
        dispatch(w, "note")
        self.assertEqual(w.active, 7)

    def test_palette(self):
        p = PaletteDialog(self.window)
        p.show()
        self.wait()
        p.set_color("#FF572A")
        self.assertEqual(p.value(), "#FF572A")
        self.click(p.spectrum, QPoint(98, 71))
        self.assertNotEqual(p.value(), "#FF572A")
        self.assertEqual(p.value(), p.spectrum.color())
        p.reject()
        for accent in ["#F56A32", "#000000", "#FFFFFF", "#777777", "#22aaee", "#90000d"]:
            for dark in [True, False]:
                t = Theme(accent, dark)
                self.assertGreaterEqual(contrast(t.accent, t.on_accent), 4.5)
                self.assertGreaterEqual(contrast(t.paper, t.edge), 3)
                self.assertGreaterEqual(contrast("#242827", t.dial), 4.5)

    def test_switcher_keyboard(self):
        w = self.window
        self.click(w.trigger)
        self.assertTrue(w.switcher.isVisible())
        self.click(w.switcher.items[2][0])
        self.assertEqual(w.active, 2)
        self.assertFalse(w.switcher.isVisible())
        self.wait()
        QTest.keyClick(w, Qt.Key_8, Qt.AltModifier)
        self.wait()
        self.assertEqual(w.active, 7)

    def test_dial(self):
        w = self.window
        dial = w.calendar.dial
        radius = round(dial.scale() * 122)
        center = dial.rect().center()
        QTest.mousePress(dial, Qt.LeftButton, Qt.NoModifier, center + QPoint(0, -radius))
        QTest.mouseMove(dial, center + QPoint(radius, 0))
        QTest.mouseRelease(dial, Qt.LeftButton, Qt.NoModifier, center + QPoint(radius, 0))
        self.assertEqual(w.cursor.day, date(2055, 7, 27))
        QTest.keyClick(dial, Qt.Key_Left)
        self.assertEqual(w.cursor.day, date(2054, 7, 27))
        w.calendar.swap()
        self.assertEqual(w.anchor, date(2054, 7, 27))
        w.calendar.select(date(1990, 7, 27))
        self.assertEqual(w.cursor.day, date(1990, 7, 27))

    def test_notes_roundtrip(self):
        w = self.window
        self.click(w.calendar.note)
        self.assertEqual(w.active, 7)
        self.type_text(w.notes.title, "First bloom")
        self.assertIn("@2040-07-27", w.notes.text())
        self.type_text(w.notes.editor, "@1990-07-27 ")
        w.show_tool(0)
        self.assertEqual(len(w.calendar.marks), 2)
        self.assertIn(1990, w.calendar.dial.anniversaries)
        self.click(w.calendar.note)
        self.assertEqual(w.notes.title.text(), "First bloom")
        self.click(w.notes.pin)
        self.assertTrue(self.store.notes()[0]["pinned"])
        w.notes.trash()
        self.assertEqual(self.store.notes(), [])
        w.notes.toggle_trash()
        w.notes.first()
        self.click(w.notes.restore)
        self.assertEqual(len(self.store.notes()), 1)

    def test_scientific(self):
        w = self.window
        w.show_tool(2)
        c = w.calculator
        for k in ["sin", "3", "0", ")", "="]:
            self.click(c.keys[k])
        self.assertEqual(c.expr.text(), "0.5")
        self.click(c.keys["mode"])
        c.expr.setText("cos(π)")
        QTest.keyClick(c.expr, Qt.Key_Return)
        self.assertEqual(c.expr.text(), "-1")
        self.assertEqual(len(self.store.tape()), 2)
        c.clip()
        self.assertIn("cos(π) = -1", w.notes.text())

    def test_conversion_and_clock(self):
        w = self.window
        w.show_tool(3)
        w.units.kind.setCurrentText("Temperature")
        w.units.amount.setText("100")
        self.assertEqual(w.units.answer.text(), "212")
        w.units.swap()
        w.units.amount.setText("32")
        self.assertEqual(w.units.answer.text(), "0")
        w.show_tool(4)
        self.assertIn("7 h  45 m", w.clock.answer.text())
        w.clock.days.setValue(2)
        self.assertIn("55 h", w.clock.answer.text())

    def test_formula(self):
        w = self.window
        w.show_tool(5)
        f = w.formulas
        self.type_text(f.name, "Area")
        self.type_text(f.expr, "width * height")
        self.assertEqual(list(f.inputs), ["width", "height"])
        f.inputs["width"].setText("8")
        f.inputs["height"].setText("3")
        self.assertEqual(f.answer.text(), "24")
        self.click(f.savebtn)
        self.assertFalse(f.dirty)
        self.assertEqual(f.list.currentText(), "Area")
        self.click(f.clipbtn)
        self.assertIn("width * height = 24", w.notes.text())

    def test_data(self):
        w = self.window
        sid = self.store.create_series(
            "Field", "cm", points=[(date(2015, 1, 1), Decimal(20)), (date(2025, 1, 1), Decimal(25))]
        )
        w.history.reload(sid)
        w.show_tool(6)
        w.history.range(120)
        self.wait()
        self.assertIn("25%", w.history.description.text())
        self.click(w.history.chart, QPoint(16, 54))
        self.click(w.history.clip)
        self.assertIn("@2015-01-01", w.notes.text())
        self.assertIn("@2025-01-01", w.notes.text())
        w.show_tool(6)
        self.click(w.history.calendar)
        self.assertEqual(w.cursor.day, date(2025, 1, 1))
        self.assertEqual(w.anchor, date(2015, 1, 1))
        self.assertIn("+25%", w.calendar.reading.value)
        self.click(w.calendar.trace)
        self.assertEqual(w.history.comparison.percent, 25)

    def test_no_horizontal_overflow(self):
        w = self.window
        for size in [(340, 420), (448, 760), (940, 660)]:
            w.resize(*size)
            for i in range(len(w.pages)):
                w.show_tool(i)
                self.wait()
                scroll = w.views[w.pages[i]]
                with self.subTest(size=size, tool=i):
                    self.assertEqual(w.size().toTuple(), size)
                    self.assertEqual(scroll.horizontalScrollBar().maximum(), 0)
                    self.assertLessEqual(w.more.geometry().right(), w.header.width())

    def test_turning_a_measurement(self):
        w = self.window
        sid = self.store.create_series(
            "Signal",
            "cm",
            points=[(date(y, 7, 27), Decimal(v)) for y, v in [(1990, 1), (2010, 2), (2040, 8)]],
        )
        w.history.reload(sid)
        w.show_tool(6)
        w.history.range(0)
        self.click(w.history.calendar)
        reading = w.calendar.reading
        self.assertTrue(reading.isVisible())
        self.assertIn("8 cm", reading.value)
        self.assertIn("+700%", reading.value)
        w.calendar.pick_year(2010)
        self.assertIn("2 cm", reading.value)
        self.click(reading)
        self.assertEqual(w.active, 6)
        self.assertEqual(w.history.comparison.delta, 1)
        self.assertEqual(w.history.comparison.percent, 100)
        self.click(w.history.calendar)
        w.calendar.swap()
        self.assertIn("-50%", reading.value)
        self.click(reading)
        self.assertEqual(w.history.comparison.percent, -50)
        w.history.toggle_link()
        self.assertFalse(reading.isVisible())

    def test_capture_and_backup(self):
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QDialog

        w = self.window
        w.show_tool(1)
        c = w.calculator
        c.expr.setText("7*8")
        c.solve()

        def fill():
            dlg = self.app.activeModalWidget()
            if isinstance(dlg, QDialog):
                dlg.layout_box.itemAt(1).widget().setText("Orbit test")
                dlg.accept()

        QTimer.singleShot(40, fill)
        c.track()
        self.assertEqual(w.active, 6)
        self.assertEqual(w.history.trace.points, ((date(2040, 7, 27), Decimal(56)),))
        w.history.on_dial()
        self.assertIn("56", w.calendar.reading.value)
        w.history.stop()

    def test_feed_offline_and_second_update(self):
        from PySide6.QtCore import QObject, Signal
        from PySide6.QtNetwork import QNetworkReply

        class Response(QObject):
            readyRead = Signal()
            finished = Signal()

            def __init__(self):
                super().__init__()
                self.payload = b""
                self.failure = False

            def setReadBufferSize(self, size):
                self.limit = size

            def abort(self):
                self.failure = True
                self.finished.emit()

            def error(self):
                return QNetworkReply.ConnectionRefusedError if self.failure else QNetworkReply.NoError

            def errorString(self):
                return "offline"

            def readAll(self):
                return self.payload

        class Network:
            def get(self, request):
                self.request = request
                return Response()

        h = self.window.history
        sid = self.store.create_series(
            "Test", "s", "https://example.invalid/example.csv", [(date(2023, 1, 1), Decimal("7"))]
        )
        h.manager = Network()
        h.reload(sid)
        self.window.show_tool(6)
        self.assertTrue(h.timer.isActive())
        self.assertEqual(h.manager.request.url().scheme(), "https")
        h.reply.abort()
        self.assertIn("failed", h.notice.text())
        self.assertEqual(h.trace.points[0][1], 7)
        h.fetch()
        h.reply.payload = b"unexpected data"
        h.reply.finished.emit()
        self.assertEqual(h.trace.points[0][1], 7)
        h.fetch()
        h.reply.payload = b"date,value\n2023-01-01,7\n2024-03-01,10"
        h.reply.finished.emit()
        self.assertEqual(len(h.trace.points), 2)
        self.assertEqual(self.store.trace(sid).points, h.trace.points)
        self.assertEqual(h.last.date().toPython(), date(2024, 3, 1))
        h.fetch()
        self.window.show_tool(0)
        self.assertIsNone(h.reply)
        self.assertFalse(h.timer.isActive())

    def test_time_arc(self):
        w = self.window
        w.show_tool(4)
        self.wait()
        face = w.clock.face
        self.click(face, face.rect().center() + QPoint(0, -round(face.height() * 0.4)))
        self.assertEqual(w.clock.start.time().hour(), 0)
        self.assertIn("6 h  15 m", w.clock.answer.text())

    def test_resize_while_calculating(self):
        w = self.window
        w.show_tool(2)
        w.calculator.expr.setText("1+1")
        for size in ((340, 420), (350, 605), (940, 620), (340, 420)):
            w.resize(*size)
            self.wait()
            self.assertEqual(w.calculator.expr.text(), "1+1")
            self.assertTrue(w.calculator.keys["sin"].isVisible())
            self.assertEqual(w.views[w.calculator].verticalScrollBar().maximum(), 0)

    def test_compact_year_scale(self):
        w = self.window
        w.resize(360, 480)
        self.wait()
        dial = w.calendar.dial
        self.assertLess(dial.height(), 100)
        self.click(dial, QPoint(dial.width() // 2 + 48, dial.height() - 15))
        self.assertEqual(w.cursor.day.year, 2042)
        QTest.keyClick(dial, Qt.Key_PageDown)
        self.assertEqual(w.cursor.day.year, 2032)
        self.assertEqual(dial.motion.state(), dial.motion.State.Running)
        w.resize(448, 760)
        self.wait()
        self.assertGreater(dial.height(), 200)

    def test_window_remembers_normal_size(self):
        w = self.window
        w.resize(381, 529)
        w.close()
        another = type(w)(self.store)
        self.assertEqual(another.size().toTuple(), (381, 529))
        another.close()

    def test_compact_six_week_month(self):
        w = self.window
        w.resize(340, 420)
        w.calendar.select(date(2026, 8, 31))
        self.wait()
        self.assertEqual(w.views[w.calendar].verticalScrollBar().maximum(), 0)

    def test_reopen_expression_from_readout(self):
        w = self.window
        w.show_tool(1)
        c = w.calculator
        self.type_text(c.expr, "91*3")
        c.solve()
        self.click(c.last)
        self.assertEqual(c.expr.text(), "91*3")

    def test_calendar_mid_height_transitions(self):
        w = self.window
        w.calendar.select(date(2026, 8, 31))
        for height in (504, 505, 520, 619, 620, 640, 670, 680, 700, 730, 760):
            w.resize(448, height)
            self.wait()
            with self.subTest(height=height):
                self.assertEqual(w.views[w.calendar].verticalScrollBar().maximum(), 0)
