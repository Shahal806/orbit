"""Palette math, application type and the common native control styles."""

from PySide6.QtGui import QColor, QFont, QFontDatabase, QPalette
from PySide6.QtWidgets import QApplication

from .icons import IconButton


def mix(a, b, f):
    a, b = QColor(a), QColor(b)
    return QColor(
        *(round(i + (j - i) * f) for i, j in zip(a.getRgb()[:3], b.getRgb()[:3], strict=True))
    ).name()


def luminance(hex_color):
    def linear(x):
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4

    return sum(
        k * linear(v)
        for k, v in zip((0.2126, 0.7152, 0.0722), QColor(hex_color).getRgbF()[:3], strict=True)
    )


def contrast(a, b):
    x, y = sorted((luminance(a), luminance(b)))
    return (y + 0.05) / (x + 0.05)


def legible(color, background, ratio=4.5):
    target = "#ffffff" if luminance(background) < 0.179 else "#000000"
    for step in range(21):
        adjusted = mix(color, target, step / 20)
        if contrast(background, adjusted) >= ratio:
            return adjusted
    return target


def font(size, weight=500, mono=False):
    result = QFont(QApplication.font())
    if mono:
        result.setFamilies(["Cascadia Mono", "Consolas", "DejaVu Sans Mono", "monospace"])
    result.setPixelSize(size)
    result.setWeight(QFont.Weight(weight))
    return result


def configure_fonts():
    available = QFontDatabase.families()
    family = next(
        (f for f in ("Inter", "Segoe UI", "Noto Sans", "Open Sans", "DejaVu Sans") if f in available),
        QApplication.font().family(),
    )
    f = QFont(family)
    f.setPixelSize(14)
    QApplication.setFont(f)


class Theme:
    def __init__(self, accent, dark):
        self.dark = dark
        self.accent = accent
        self.paper = "#1a1d1d" if dark else "#f8f7f2"
        self.ink = "#f0f1eb" if dark else "#202422"
        self.shell = "#222626" if dark else "#eae9e2"
        self.surface = "#282d2c" if dark else "#ffffff"
        self.raised = "#323635" if dark else "#efefe9"
        self.muted = "#b6bdb8" if dark else "#626862"
        self.line = "#404645" if dark else "#d8d9d2"
        self.error = "#ffb7a3" if dark else "#9b321d"
        self.soft = mix(self.paper, accent, 0.17)
        self.accent_ink = legible(accent, self.paper)
        self.edge = legible(accent, self.paper, 3.05)
        self.on_accent = legible("#000000", accent)
        if contrast("#ffffff", accent) > contrast("#000000", accent):
            self.on_accent = "#ffffff"
        self.dial = legible(accent, "#242827")
        self.hover = mix(self.paper, self.ink, 0.08)

    def apply(self):
        app = QApplication.instance()
        palette = app.palette()
        for role, color in [
            (QPalette.Window, self.paper),
            (QPalette.WindowText, self.ink),
            (QPalette.Base, self.surface),
            (QPalette.AlternateBase, self.raised),
            (QPalette.Button, self.paper),
            (QPalette.ButtonText, self.ink),
            (QPalette.Text, self.ink),
            (QPalette.PlaceholderText, self.muted),
            (QPalette.Highlight, self.accent),
            (QPalette.HighlightedText, self.on_accent),
            (QPalette.ToolTipBase, self.surface),
            (QPalette.ToolTipText, self.ink),
        ]:
            palette.setColor(role, QColor(color))
        app.setPalette(palette)
        app.setStyleSheet(self.css())
        for obj in app.allWidgets():
            if isinstance(obj, IconButton):
                obj.refresh(self)

    def css(self):
        return f"""
        QWidget {{ color:{self.ink}; selection-background-color:{self.accent}; selection-color:{self.on_accent}; }}
        QDialog, QWidget#page, QWidget#header, QScrollArea, QWidget#blank {{ background:{self.paper}; }}
        QWidget#instrument {{background:qradialgradient(cx:0.46,cy:0.24,radius:0.91,fx:0.46,fy:0.24,stop:0 #353d39,stop:1 #121716);}}
        QWidget#header {{border-bottom:1px solid {self.line};}}
        QFrame#separator {{background:{self.line};border:0;}}
        QLabel {{background:transparent; border:none;}}
        QLabel#muted {{color:{self.muted}; font-size:13px;}}
        QLabel#caption {{color:{self.muted}; font-size:11px; font-weight:600; letter-spacing:1px;}}
        QLabel#result {{font-size:22px; font-weight:600;}}
        QLabel#heading {{font-size:19px; font-weight:600;}}
        QLabel#error {{color:{self.error};font-size:13px;}}
        QPushButton, QToolButton {{border:1px solid {self.line};color:{self.ink};background:{self.surface};border-radius:9px;padding:0 10px;font-weight:500;}}
        QPushButton#flat, QToolButton, QPushButton#switch {{background:transparent; border:1px solid transparent; padding:0 5px;}}
        QPushButton#switch {{font-size:17px;font-weight:600;}}
        QPushButton#soft {{background:{self.raised};border-color:transparent;}}
        QPushButton:hover,QToolButton:hover,QPushButton#switch:hover,QPushButton#flat:hover,QPushButton#soft:hover {{background:{self.hover};}}
        QPushButton:pressed,QToolButton:pressed,QPushButton#flat:pressed {{background:{self.line};}}
        QPushButton#action, QPushButton:checked, QToolButton:checked {{background:{self.accent};color:{self.on_accent};border-color:{self.edge};font-weight:600;}}
        QPushButton#action:hover {{background:{mix(self.accent, self.on_accent, 0.08)};}}
        QPushButton:disabled, QToolButton:disabled {{color:{self.muted};background:{self.raised};border:none;}}
        QPushButton:focus,QToolButton:focus,QPushButton#switch:focus,QPushButton#flat:focus {{border:1px solid {self.edge};}}
        QLineEdit,QAbstractSpinBox,QComboBox,QPlainTextEdit,QListWidget {{
            border:1px solid {self.line};border-radius:9px;padding:6px 9px;background:{self.surface};
        }}
        QPushButton[keypad="digit"] {{border:1px solid {self.line}; border-bottom:3px solid {self.line};border-radius:11px;padding:0;}}
        QPushButton[keypad="digit"]:pressed {{border-bottom:1px solid {self.edge};background:{self.hover};}}
        QPushButton[keypad="digit"]:focus {{border-color:{self.edge};}}
        QPushButton#soft[keypad="operator"] {{background:{self.soft};color:{legible(self.accent, self.soft)};padding:0;font-weight:600;}}
        QPushButton#soft[keypad="operator"]:hover {{background:{mix(self.raised, self.accent, 0.28)};}}
        QPushButton#previous, QPushButton#previous:disabled {{text-align:right;color:{self.muted};background:transparent;padding:0;border:0;font-size:13px;}}
        QPushButton#previous:enabled {{color:{self.accent_ink};}}
        QPushButton#previous:hover:enabled,QPushButton#previous:focus {{background:{self.hover};}}
        QLineEdit:focus,QComboBox:focus,QAbstractSpinBox:focus,QPlainTextEdit:focus,QListWidget:focus {{border-color:{self.edge};}}
        QComboBox {{padding-right:22px;}}
        QComboBox::drop-down {{width:24px;border:none;}}
        QComboBox QAbstractItemView {{background:{self.surface};padding:4px;outline:none;selection-background-color:{self.soft};selection-color:{self.ink};}}
        QComboBox QAbstractItemView::item {{min-height:30px;}}
        QLineEdit#noteTitle,QPlainTextEdit#paper {{ background:transparent;border:none;padding:2px; }}
        QLineEdit#expression {{background:#202523;color:#f8f8ee;border:1px solid #353936;padding:10px 12px;border-radius:11px;}}
        QLineEdit#expression:focus {{border-color:{self.dial};}}
        QListWidget {{padding:3px;outline:none;}}
        QListWidget::item {{border-radius:6px;border:none;padding:7px 9px;}}
        QListWidget::item:selected {{background:{self.soft};color:{self.ink};}}
        QListWidget::item:hover {{background:{self.hover};}}
        QScrollArea {{border:0;}}
        QScrollBar:vertical {{background:transparent;width:8px;margin:2px 1px;}}
        QScrollBar::handle:vertical {{background:{mix(self.paper, self.ink, 0.3)};border-radius:3px;min-height:30px;}}
        QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {{height:0;}}
        QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical {{background:none;}}
        QFrame#toolMenu {{background:{self.surface};border:1px solid {self.line};border-radius:12px;}}
        QPushButton#item {{background:transparent;border:1px solid transparent;}}
        QPushButton#item[current="true"] {{background:{self.soft};}}
        QPushButton#item:hover {{background:{self.hover};}}
        QPushButton#item:focus {{border:1px solid {self.edge};}}
        QMenu {{background:{self.surface};border:1px solid {self.line};padding:6px;}}
        QMenu::item {{padding:9px 19px;border-radius:5px;}}
        QMenu::item:selected {{background:{self.hover};}}
        QToolTip {{background:{self.ink};color:{self.paper};border:0;padding:5px;}}
        """
