"""Desktop entry point. One window and one SQLite writer per workspace."""

import argparse
import hashlib
import sqlite3
import sys
from datetime import date
from pathlib import Path

from PySide6.QtCore import QLockFile, QStandardPaths, Qt, QTimer
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication, QMessageBox

from . import __version__
from .dates import parse_day
from .store import Store
from .ui.theme import configure_fonts
from .ui.window import CONTROLS, TOOLS, Window


def flags(args=None):
    parser = argparse.ArgumentParser(prog="Orbit")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--data-dir", type=Path, help="Use a separate workspace directory")
    commands = parser.add_mutually_exclusive_group()
    commands.add_argument("--toggle", action="store_true", help="Show or hide the current window")
    commands.add_argument("--quick-note", action="store_true", help="Open a new note")
    commands.add_argument("--date", type=parse_day, metavar="YYYY-MM-DD", help="Select a date")
    commands.add_argument("--tool", type=str.capitalize, choices=TOOLS)
    commands.add_argument("--smoke", action="store_true", help="Check a temporary workspace and exit")
    return parser.parse_args(args)


def request(args):
    if args.toggle:
        return "toggle"
    if args.quick_note:
        return "note"
    if args.date:
        return str(args.date)
    return args.tool or "show"


def dispatch(win, command):
    if command == "toggle" and win.isVisible() and not win.isMinimized():
        win.hide()
        return
    if win.isMinimized():
        win.showNormal()
    else:
        win.show()
    win.raise_()
    win.activateWindow()
    if command == "note":
        win.quick()
    elif command in TOOLS:
        win.show_tool(TOOLS.index(command))
    elif len(command) == 10:
        try:
            win.calendar.select(parse_day(command))
        except ValueError:
            return
        win.show_tool(0)


def smoke(app):
    store = Store(":memory:")
    window = Window(store, date(2040, 7, 27))
    window.show()
    try:
        for i in range(len(TOOLS)):
            window.show_tool(i)
            app.processEvents()
            assert not window.grab().isNull()
        window.quick()
        window.notes.title.setText("Test")
        window.notes.editor.setPlainText("@2040-07-27")
        window.show_tool(0)
        assert window.calendar.marks.get(date(2040, 7, 27)) == 1
        from decimal import Decimal

        sid = store.create_series(
            "Test", "m", points=[(date(2030, 7, 27), Decimal("5")), (date(2040, 7, 27), Decimal("6"))]
        )
        window.history.reload(sid)
        window.show_tool(6)
        window.history.range(120)
        assert window.history.comparison.percent == 20
        window.history.on_dial()
        assert window.calendar.reading.trace is not None
        window.pin.click()
        window.toggle_dark()
        assert window.windowFlags() & CONTROLS == CONTROLS
        assert window.windowFlags() & Qt.WindowStaysOnTopHint
        window.show_tool(2)
        window.calculator.expr.setText("sqrt(144)+2")
        window.calculator.solve()
        assert window.calculator.expr.text() == "14"
        window.show_tool(0)
        app.processEvents()
        if sys.stdout:
            print("Orbit desktop checks passed.")
    finally:
        window.close()
        store.close()
    return 0


def main(argv=None):
    args = flags(argv)
    app = QApplication([sys.argv[0]])
    app.setApplicationName("Orbit")
    app.setApplicationVersion(__version__)
    app.setDesktopFileName("orbit")
    app.setStyle("Fusion")
    configure_fonts()
    failed = []

    def exception(kind, value, traceback):
        failed.append(value)
        if sys.stderr:
            sys.__excepthook__(kind, value, traceback)
        if not args.smoke:
            box = QMessageBox()
            box.setTextFormat(Qt.PlainText)
            box.setWindowTitle("Orbit")
            box.setText(str(value)[:400])
            box.exec()

    sys.excepthook = exception
    if args.smoke:
        try:
            result = smoke(app)
            return result or int(bool(failed))
        except Exception as e:
            if sys.stderr:
                sys.__excepthook__(type(e), e, e.__traceback__)
            return 1
    root = args.data_dir or Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation))
    root = root.expanduser().resolve()
    try:
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
    except OSError as e:
        QMessageBox.warning(None, "Orbit", str(e))
        return 1
    lock = QLockFile(str(root / "desktop.lock"))
    address = "orbit-" + hashlib.sha256(str(root).encode()).hexdigest()[:24]
    if not lock.tryLock(100):
        client = QLocalSocket()
        client.connectToServer(address)
        if not client.waitForConnected(1200):
            QMessageBox.warning(None, "Orbit", "Workspace already in use.")
            return 1
        client.write((request(args) + "\n").encode())
        client.waitForBytesWritten(1000)
        return 0
    try:
        store = Store(root / "orbit.sqlite3")
    except (sqlite3.Error, ValueError) as e:
        QMessageBox.warning(None, "Orbit", str(e))
        return 1
    server = QLocalServer()
    server.setSocketOptions(QLocalServer.UserAccessOption)
    QLocalServer.removeServer(address)
    if not server.listen(address):
        QMessageBox.warning(None, "Orbit", server.errorString())
        return 1
    win = Window(store, args.date)

    def receive():
        socket = server.nextPendingConnection()
        if socket is None:
            return

        def read():
            if socket.canReadLine():
                command = bytes(socket.readLine(48)).decode("ascii", errors="ignore").strip()
                if not QApplication.activeModalWidget():
                    dispatch(win, command)
                socket.disconnectFromServer()

        socket.readyRead.connect(read)
        socket.disconnected.connect(socket.deleteLater)
        QTimer.singleShot(2000, socket, socket.disconnectFromServer)
        read()

    server.newConnection.connect(receive)
    dispatch(win, request(args))
    result = app.exec()
    server.close()
    store.close()
    lock.unlock()
    return result


if __name__ == "__main__":
    sys.exit(main())
