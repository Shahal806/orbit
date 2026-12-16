import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import sys
import unittest
from datetime import date

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from orbit.store import Store
from orbit.ui.theme import configure_fonts
from orbit.ui.window import Window


class WindowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setStyle("Fusion")
        configure_fonts()

    def setUp(self):
        self.errors = []
        self.previous = sys.excepthook
        sys.excepthook = lambda kind, value, traceback: self.errors.append(value)
        self.store = Store(":memory:")
        self.window = Window(self.store, date(2040, 7, 27))
        self.window.show()
        self.wait()

    def tearDown(self):
        self.window.formulas.dirty = False
        self.window.close()
        self.window.deleteLater()
        self.wait()
        self.store.close()
        sys.excepthook = self.previous
        self.assertFalse(self.errors, self.errors)

    def wait(self):
        self.app.processEvents()
        QTest.qWait(3)

    def click(self, w, point=None):
        QTest.mouseClick(w, Qt.LeftButton, Qt.NoModifier, point or w.rect().center())
        self.wait()

    def type_text(self, w, text):
        w.setFocus()
        QTest.keyClicks(w, text)
        self.wait()
